// Moteur d'inference integre CodeMaster : JNI autour de llama.cpp.
// Adapte de examples/llama.android (llama.cpp v1.0.0, licence MIT).
// Un seul modele charge a la fois ; tous les appels viennent d'un seul fil Java (LocalEngine est synchronise).
#include <android/log.h>
#include <jni.h>
#include <algorithm>
#include <sstream>
#include <string>
#include <vector>
#include <unistd.h>

#include "logging.h"
#include "sampling.h"
#include "chat.h"
#include "common.h"
#include "llama.h"

static constexpr int N_THREADS_MIN      = 2;
static constexpr int N_THREADS_MAX      = 4;
static constexpr int N_THREADS_HEADROOM = 2;
static constexpr int OVERFLOW_HEADROOM  = 4;
static constexpr int BATCH_SIZE         = 512;

static constexpr const char * ROLE_SYSTEM    = "system";
static constexpr const char * ROLE_USER      = "user";
static constexpr const char * ROLE_ASSISTANT = "assistant";

static llama_model                 * g_model   = nullptr;
static llama_context               * g_context = nullptr;
static common_batch                  g_batch;
static common_chat_templates_ptr     g_chat_templates;
static common_sampler              * g_sampler = nullptr;
static int                           g_n_ctx   = 4096;

static std::vector<common_chat_msg>  g_chat_msgs;
static llama_pos                     g_system_prompt_position = 0;
static llama_pos                     g_current_position       = 0;
static llama_pos                     g_stop_generation_position = 0;
static std::string                   g_cached_token_chars;
static std::ostringstream            g_assistant_ss;

static void android_log_callback(enum ggml_log_level level, const char * text, void * /*user_data*/) {
    int priority = ANDROID_LOG_INFO;
    switch (level) {
        case GGML_LOG_LEVEL_ERROR: priority = ANDROID_LOG_ERROR; break;
        case GGML_LOG_LEVEL_WARN:  priority = ANDROID_LOG_WARN;  break;
        case GGML_LOG_LEVEL_DEBUG: priority = ANDROID_LOG_DEBUG; break;
        default: break;
    }
    __android_log_write(priority, CM_TAG, text);
}

static std::string jstring_to_string(JNIEnv * env, jstring value) {
    if (value == nullptr) return std::string();
    const char * chars = env->GetStringUTFChars(value, nullptr);
    std::string result(chars ? chars : "");
    if (chars) env->ReleaseStringUTFChars(value, chars);
    return result;
}

static bool is_valid_utf8(const char * string) {
    if (!string) return true;
    const auto * bytes = (const unsigned char *) string;
    int num;
    while (*bytes != 0x00) {
        if ((*bytes & 0x80) == 0x00)      num = 1;
        else if ((*bytes & 0xE0) == 0xC0) num = 2;
        else if ((*bytes & 0xF0) == 0xE0) num = 3;
        else if ((*bytes & 0xF8) == 0xF0) num = 4;
        else return false;
        bytes += 1;
        for (int i = 1; i < num; ++i) {
            if ((*bytes & 0xC0) != 0x80) return false;
            bytes += 1;
        }
    }
    return true;
}

static void reset_short_term_states() {
    g_stop_generation_position = 0;
    g_cached_token_chars.clear();
    g_assistant_ss.str("");
}

static void reset_long_term_states(const bool clear_kv_cache = true) {
    g_chat_msgs.clear();
    g_system_prompt_position = 0;
    g_current_position = 0;
    if (clear_kv_cache && g_context != nullptr) {
        llama_memory_clear(llama_get_memory(g_context), false);
    }
}

// Decalage de contexte : on jette la moitie la plus ancienne des jetons apres le message systeme.
static void shift_context() {
    const int n_discard = (g_current_position - g_system_prompt_position) / 2;
    LOGi("shift_context : %d jetons ecartes", n_discard);
    llama_memory_seq_rm(llama_get_memory(g_context), 0, g_system_prompt_position, g_system_prompt_position + n_discard);
    llama_memory_seq_add(llama_get_memory(g_context), 0, g_system_prompt_position + n_discard, g_current_position, -n_discard);
    g_current_position -= n_discard;
}

static std::string chat_add_and_format(const std::string & role, const std::string & content) {
    common_chat_msg new_msg;
    new_msg.role = role;
    new_msg.content = content;
    auto formatted = common_chat_format_single(g_chat_templates.get(), g_chat_msgs, new_msg, role == ROLE_USER, /* use_jinja */ false);
    g_chat_msgs.push_back(new_msg);
    return formatted;
}

static int decode_tokens_in_batches(const llama_tokens & tokens, const llama_pos start_pos, const bool compute_last_logit) {
    for (int i = 0; i < (int) tokens.size(); i += BATCH_SIZE) {
        const int cur_batch_size = std::min((int) tokens.size() - i, BATCH_SIZE);
        g_batch.clear();
        if (start_pos + i + cur_batch_size >= g_n_ctx - OVERFLOW_HEADROOM) {
            LOGw("Le lot ne tient pas dans le contexte : decalage");
            shift_context();
        }
        for (int j = 0; j < cur_batch_size; j++) {
            const llama_token token_id = tokens[i + j];
            const llama_pos position = start_pos + i + j;
            const bool want_logit = compute_last_logit && (i + j == (int) tokens.size() - 1);
            g_batch.add(token_id, position, 0, want_logit);
        }
        if (llama_process(g_context, LLAMA_PROCESS_TYPE_DECODE, g_batch.get()) != 0) {
            LOGe("llama_process a echoue pendant le traitement du prompt");
            return 1;
        }
    }
    return 0;
}

extern "C" JNIEXPORT void JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_init(JNIEnv *, jclass, jstring /*nativeLibDir*/) {
    llama_log_set(android_log_callback, nullptr);
    llama_backend_init();
    LOGi("Backend llama.cpp initialise");
}

extern "C" JNIEXPORT jint JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_load(JNIEnv * env, jclass, jstring jmodel_path) {
    const std::string model_path = jstring_to_string(env, jmodel_path);
    LOGi("Chargement du modele : %s", model_path.c_str());
    llama_model_params model_params = llama_model_default_params();
    llama_model * model = llama_model_load_from_file(model_path.c_str(), model_params);
    if (!model) return 1;
    g_model = model;
    return 0;
}

extern "C" JNIEXPORT jint JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_prepare(JNIEnv *, jclass, jint n_ctx, jfloat temperature) {
    if (!g_model) return 1;
    g_n_ctx = n_ctx;
    const int n_threads = std::max(N_THREADS_MIN, std::min(N_THREADS_MAX,
                                   (int) sysconf(_SC_NPROCESSORS_ONLN) - N_THREADS_HEADROOM));
    LOGi("prepare : %d fils, contexte %d", n_threads, g_n_ctx);
    llama_context_params ctx_params = llama_context_default_params();
    ctx_params.n_ctx = g_n_ctx;
    ctx_params.n_batch = BATCH_SIZE;
    ctx_params.n_ubatch = BATCH_SIZE;
    ctx_params.n_threads = n_threads;
    ctx_params.n_threads_batch = n_threads;
    llama_context * context = llama_init_from_model(g_model, ctx_params);
    if (!context) {
        LOGe("llama_init_from_model a renvoye null");
        return 2;
    }
    g_context = context;
    g_batch = common_batch(context);
    g_chat_templates = common_chat_templates_init(g_model, "");
    common_params_sampling sparams;
    sparams.temp = temperature;
    sparams.penalty_last_n = 256;   // evite les boucles de repetition d'un petit modele
    sparams.penalty_repeat = 1.15f;
    g_sampler = common_sampler_init(g_model, sparams);
    if (!g_sampler) return 3;
    return 0;
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_systemInfo(JNIEnv * env, jclass) {
    return env->NewStringUTF(llama_print_system_info());
}

extern "C" JNIEXPORT jint JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_processSystemPrompt(JNIEnv * env, jclass, jstring jsystem_prompt) {
    if (!g_context) return 1;
    reset_long_term_states();
    reset_short_term_states();
    if (g_sampler) common_sampler_reset(g_sampler);

    const std::string system_prompt = jstring_to_string(env, jsystem_prompt);
    std::string formatted = system_prompt;
    const bool has_chat_template = common_chat_templates_was_explicit(g_chat_templates.get());
    if (has_chat_template) {
        formatted = chat_add_and_format(ROLE_SYSTEM, system_prompt);
    }
    const auto system_tokens = common_tokenize(g_context, formatted, has_chat_template, has_chat_template);
    if ((int) system_tokens.size() > g_n_ctx - OVERFLOW_HEADROOM) {
        LOGe("Message systeme trop long : %d jetons", (int) system_tokens.size());
        return 1;
    }
    if (decode_tokens_in_batches(system_tokens, g_current_position, false)) return 2;
    g_system_prompt_position = g_current_position = (int) system_tokens.size();
    return 0;
}

extern "C" JNIEXPORT jint JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_processUserPrompt(JNIEnv * env, jclass, jstring juser_prompt, jint n_predict) {
    if (!g_context) return 1;
    reset_short_term_states();

    const std::string user_prompt = jstring_to_string(env, juser_prompt);
    std::string formatted = user_prompt;
    const bool has_chat_template = common_chat_templates_was_explicit(g_chat_templates.get());
    if (has_chat_template) {
        formatted = chat_add_and_format(ROLE_USER, user_prompt);
    }
    auto user_tokens = common_tokenize(g_context, formatted, has_chat_template, has_chat_template);

    const int max_batch_size = g_n_ctx - OVERFLOW_HEADROOM;
    if ((int) user_tokens.size() > max_batch_size) {
        LOGw("Message trop long : %d jetons ignores", (int) user_tokens.size() - max_batch_size);
        user_tokens.resize(max_batch_size);
    }
    const int user_size = (int) user_tokens.size();
    if (decode_tokens_in_batches(user_tokens, g_current_position, true)) return 2;
    g_current_position += user_size;
    g_stop_generation_position = g_current_position + n_predict;
    return 0;
}

// Renvoie le prochain morceau de texte, "" si l'octet UTF-8 est incomplet, null a la fin.
extern "C" JNIEXPORT jstring JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_generateNextToken(JNIEnv * env, jclass) {
    if (!g_context || !g_sampler) return nullptr;
    if (g_current_position >= g_n_ctx - OVERFLOW_HEADROOM) {
        shift_context();
    }
    if (g_current_position >= g_stop_generation_position) {
        chat_add_and_format(ROLE_ASSISTANT, g_assistant_ss.str());
        return nullptr;
    }

    const auto new_token_id = common_sampler_sample(g_sampler, g_context, -1);
    common_sampler_accept(g_sampler, new_token_id, true);

    g_batch.clear();
    g_batch.add(new_token_id, g_current_position, 0, true);
    if (llama_process(g_context, LLAMA_PROCESS_TYPE_DECODE, g_batch.get()) != 0) {
        LOGe("llama_process a echoue pendant la generation");
        return nullptr;
    }
    g_current_position++;

    if (llama_vocab_is_eog(llama_model_get_vocab(g_model), new_token_id)) {
        chat_add_and_format(ROLE_ASSISTANT, g_assistant_ss.str());
        return nullptr;
    }

    g_cached_token_chars += common_token_to_piece(g_context, new_token_id);
    if (is_valid_utf8(g_cached_token_chars.c_str())) {
        jstring result = env->NewStringUTF(g_cached_token_chars.c_str());
        g_assistant_ss << g_cached_token_chars;
        g_cached_token_chars.clear();
        return result;
    }
    return env->NewStringUTF("");
}

extern "C" JNIEXPORT void JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_unload(JNIEnv *, jclass) {
    if (g_context) reset_long_term_states(false);
    reset_short_term_states();
    if (g_sampler) { common_sampler_free(g_sampler); g_sampler = nullptr; }
    g_chat_templates.reset();
    g_batch = common_batch();
    if (g_context) { llama_free(g_context); g_context = nullptr; }
    if (g_model) { llama_model_free(g_model); g_model = nullptr; }
}

extern "C" JNIEXPORT void JNICALL
Java_com_codemaster_cybersync_engine_LlamaNative_shutdown(JNIEnv *, jclass) {
    llama_backend_free();
}
