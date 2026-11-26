package com.codemaster.cybersync.engine;

/** Pont JNI vers libcodemaster-engine.so (llama.cpp). Ne pas appeler directement : utiliser LocalEngine. */
final class LlamaNative {
    static {
        System.loadLibrary("codemaster-engine");
    }

    private LlamaNative() { }

    static native void init(String nativeLibDir);
    static native int load(String modelPath);
    static native int prepare(int contextSize, float temperature);
    static native String systemInfo();
    static native int processSystemPrompt(String systemPrompt);
    static native int processUserPrompt(String userPrompt, int maxNewTokens);
    static native String generateNextToken();
    static native void unload();
    static native void shutdown();
}
