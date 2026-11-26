#pragma once

#include <android/log.h>

#define CM_TAG "CodeMasterEngine"
#define LOGi(...) __android_log_print(ANDROID_LOG_INFO, CM_TAG, __VA_ARGS__)
#define LOGd(...) __android_log_print(ANDROID_LOG_DEBUG, CM_TAG, __VA_ARGS__)
#define LOGw(...) __android_log_print(ANDROID_LOG_WARN, CM_TAG, __VA_ARGS__)
#define LOGe(...) __android_log_print(ANDROID_LOG_ERROR, CM_TAG, __VA_ARGS__)
#define LOGv(...) ((void)0)
