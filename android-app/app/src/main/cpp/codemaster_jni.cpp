#include <jni.h>
#include <android/log.h>
#include <llama.h>
#include <algorithm>
#include <mutex>
#include <string>
#include <vector>

#define CM_LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "CodeMasterNative", __VA_ARGS__)

namespace {
std::mutex engine_mutex;
llama_model * model = nullptr;
llama_context * context = nullptr;
const llama_vocab * vocab = nullptr;
std::string loaded_path;
bool backend_ready = false;

void release_locked() {
    if (context) {
        llama_free(context);
        context = nullptr;
    }
    if (model) {
        llama_model_free(model);
        model = nullptr;
    }
    vocab = nullptr;
    loaded_path.clear();
}

void throw_java(JNIEnv * env, const std::string & message) {
    jclass type = env->FindClass("java/lang/IllegalStateException");
    if (type) env->ThrowNew(type, message.c_str());
}

std::string from_java(JNIEnv * env, jstring value) {
    if (!value) return {};
    const char * chars = env->GetStringUTFChars(value, nullptr);
    if (!chars) return {};
    std::string result(chars);
    env->ReleaseStringUTFChars(value, chars);
    return result;
}
}

extern "C" JNIEXPORT jboolean JNICALL
Java_com_codemaster_cybersync_LocalLlamaEngine_nativeLoadModel(
        JNIEnv * env, jclass, jstring path_value, jint threads, jint context_size) {
    std::lock_guard<std::mutex> lock(engine_mutex);
    const std::string path = from_java(env, path_value);
    if (path.empty()) {
        throw_java(env, "Chemin du modèle GGUF vide.");
        return JNI_FALSE;
    }
    if (context && model && loaded_path == path) return JNI_TRUE;

    release_locked();
    if (!backend_ready) {
        llama_backend_init();
        backend_ready = true;
    }

    llama_model_params model_params = llama_model_default_params();
    model_params.n_gpu_layers = 0;
    model = llama_model_load_from_file(path.c_str(), model_params);
    if (!model) {
        throw_java(env, "Impossible de charger ce fichier GGUF. Vérifie son intégrité et son format.");
        return JNI_FALSE;
    }

    llama_context_params context_params = llama_context_default_params();
    context_params.n_ctx = static_cast<uint32_t>(std::max(512, std::min(4096, context_size)));
    context_params.n_batch = 256;
    context_params.n_ubatch = 128;
    context_params.n_threads = std::max(2, std::min(6, static_cast<int>(threads)));
    context_params.n_threads_batch = context_params.n_threads;
    context_params.offload_kqv = false;
    context = llama_init_from_model(model, context_params);
    if (!context) {
        release_locked();
        throw_java(env, "Le modèle est chargé, mais la mémoire disponible ne permet pas de créer le contexte.");
        return JNI_FALSE;
    }

    vocab = llama_model_get_vocab(model);
    if (!vocab) {
        release_locked();
        throw_java(env, "Le vocabulaire du modèle GGUF est absent.");
        return JNI_FALSE;
    }
    loaded_path = path;
    return JNI_TRUE;
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_codemaster_cybersync_LocalLlamaEngine_nativeComplete(
        JNIEnv * env, jclass, jstring prompt_value, jint max_tokens) {
    std::lock_guard<std::mutex> lock(engine_mutex);
    if (!model || !context || !vocab) {
        throw_java(env, "Aucun modèle local n'est chargé.");
        return nullptr;
    }

    const std::string prompt = from_java(env, prompt_value);
    if (prompt.empty()) {
        throw_java(env, "Le prompt est vide.");
        return nullptr;
    }

    llama_memory_clear(llama_get_memory(context), true);
    std::vector<llama_token> tokens(std::max<size_t>(prompt.size() + 16, 256));
    int32_t token_count = llama_tokenize(
            vocab, prompt.c_str(), static_cast<int32_t>(prompt.size()),
            tokens.data(), static_cast<int32_t>(tokens.size()), true, true);
    if (token_count < 0) {
        tokens.resize(static_cast<size_t>(-token_count));
        token_count = llama_tokenize(
                vocab, prompt.c_str(), static_cast<int32_t>(prompt.size()),
                tokens.data(), static_cast<int32_t>(tokens.size()), true, true);
    }
    if (token_count <= 0 || token_count > 1600) {
        throw_java(env, "Conversation trop longue : 1600 tokens maximum sont réservés au contexte et à la réponse mobile. Réduis l'historique et réessaie.");
        return nullptr;
    }
    tokens.resize(static_cast<size_t>(token_count));

    llama_batch_ext * batch = llama_batch_ext_init(context);
    if (!batch) {
        throw_java(env, "Impossible d'allouer le lot de tokens du moteur local.");
        return nullptr;
    }

    for (int32_t offset = 0; offset < token_count; offset += 256) {
        const int32_t count = std::min<int32_t>(256, token_count - offset);
        for (int32_t i = 0; i < count; ++i) {
            const int32_t absolute_index = offset + i;
            const int32_t index = llama_batch_ext_add_token(batch, 0, tokens[absolute_index]);
            const llama_pos position = absolute_index;
            if (index < 0 || !llama_batch_ext_set_pos(batch, index, &position)
                    || !llama_batch_ext_set_output_logits(batch, index, absolute_index == token_count - 1)) {
                llama_batch_ext_free(batch);
                throw_java(env, "Impossible de préparer les tokens du prompt pour le moteur local.");
                return nullptr;
            }
        }
        if (llama_process(context, LLAMA_PROCESS_TYPE_DECODE, batch) != 0) {
            llama_batch_ext_free(batch);
            throw_java(env, "Échec du pré-remplissage du contexte. Réduis l'historique et réessaie.");
            return nullptr;
        }
        llama_batch_ext_clear(batch);
    }

    llama_sampler_chain_params sampler_params = llama_sampler_chain_default_params();
    llama_sampler * sampler = llama_sampler_chain_init(sampler_params);
    if (!sampler) {
        llama_batch_ext_free(batch);
        throw_java(env, "Impossible d'initialiser l'échantillonneur.");
        return nullptr;
    }
    llama_sampler_chain_add(sampler, llama_sampler_init_top_k(40));
    llama_sampler_chain_add(sampler, llama_sampler_init_top_p(0.9f, 1));
    llama_sampler_chain_add(sampler, llama_sampler_init_temp(0.7f));
    llama_sampler_chain_add(sampler, llama_sampler_init_dist(LLAMA_DEFAULT_SEED));

    std::string output;
    const int limit = std::max(1, std::min(384, static_cast<int>(max_tokens)));
    llama_pos next_position = token_count;
    bool generation_failed = false;
    for (int i = 0; i < limit; ++i) {
        const llama_token token = llama_sampler_sample(sampler, context, -1);
        if (llama_vocab_is_eog(vocab, token)) break;

        char piece[512];
        const int piece_size = llama_token_to_piece(vocab, token, piece, sizeof(piece), 0, true);
        if (piece_size > 0) output.append(piece, static_cast<size_t>(piece_size));

        const int32_t index = llama_batch_ext_add_token(batch, 0, token);
        if (index < 0 || !llama_batch_ext_set_pos(batch, index, &next_position)
                || !llama_batch_ext_set_output_logits(batch, index, true)
                || llama_process(context, LLAMA_PROCESS_TYPE_DECODE, batch) != 0) {
            generation_failed = true;
            break;
        }
        ++next_position;
        llama_batch_ext_clear(batch);
    }
    llama_sampler_free(sampler);
    llama_batch_ext_free(batch);

    if (generation_failed) {
        throw_java(env, "Le moteur local a rencontré une erreur pendant la génération. Réessaie avec une conversation plus courte.");
        return nullptr;
    }

    if (output.empty()) {
        throw_java(env, "Le modèle n'a généré aucun texte. Vérifie le modèle et réessaie.");
        return nullptr;
    }
    return env->NewStringUTF(output.c_str());
}

extern "C" JNIEXPORT void JNICALL
Java_com_codemaster_cybersync_LocalLlamaEngine_nativeReleaseModel(JNIEnv *, jclass) {
    std::lock_guard<std::mutex> lock(engine_mutex);
    release_locked();
}
