package com.codemaster.cybersync;

public final class LocalLlamaEngine {
    private static volatile boolean libraryLoaded;
    private static volatile String libraryError;
    private static boolean modelLoaded;

    static {
        try {
            System.loadLibrary("codemaster_native");
            libraryLoaded = true;
        } catch (Throwable error) {
            libraryLoaded = false;
            libraryError = error.getClass().getSimpleName() + ": " + error.getMessage();
        }
    }

    private LocalLlamaEngine() {}

    public static boolean isAvailable() {
        return libraryLoaded;
    }

    public static String availabilityError() {
        return libraryError == null ? "Bibliothèque native indisponible." : libraryError;
    }

    public static synchronized void loadModel(String path, int threads, int contextSize) {
        if (!libraryLoaded) throw new IllegalStateException(availabilityError());
        modelLoaded = nativeLoadModel(path, threads, contextSize);
        if (!modelLoaded) throw new IllegalStateException("Le moteur n'a pas pu charger le modèle.");
    }

    public static synchronized String complete(String prompt, int maxTokens) {
        if (!libraryLoaded) throw new IllegalStateException(availabilityError());
        if (!modelLoaded) throw new IllegalStateException("Charge d'abord un modèle GGUF.");
        String result = nativeComplete(prompt, maxTokens);
        if (result == null || result.trim().isEmpty()) throw new IllegalStateException("Le modèle n'a pas renvoyé de réponse.");
        return result;
    }

    public static synchronized void releaseModel() {
        if (libraryLoaded && modelLoaded) nativeReleaseModel();
        modelLoaded = false;
    }

    private static native boolean nativeLoadModel(String path, int threads, int contextSize);
    private static native String nativeComplete(String prompt, int maxTokens);
    private static native void nativeReleaseModel();
}
