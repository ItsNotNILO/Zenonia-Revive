#include <jni.h>
#include <android/asset_manager_jni.h>
#include <android/log.h>

#include "guest.h"

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "Zenonia2Bridge", __VA_ARGS__)

namespace {
jclass g_activityClass = nullptr;
jmethodID g_soundMethod = nullptr;

void drainSound(JNIEnv* env) {
    if (!g_activityClass || !g_soundMethod) return;
    for (const auto& e : guest::drainSoundEvents()) {
        env->CallStaticVoidMethod(g_activityClass, g_soundMethod,
                                  e.kind, e.id, e.vol, e.loop != 0);
        if (env->ExceptionCheck()) env->ExceptionClear();
    }
}
}  // namespace

extern "C" JNIEXPORT jstring JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeInit(JNIEnv* env, jclass,
                                                jobject assetManager,
                                                jstring filesDir) {
    if (!g_activityClass) {
        jclass cls = env->FindClass("br/zenonia2/pocof6/MainActivity");
        if (cls) {
            g_activityClass = (jclass)env->NewGlobalRef(cls);
            g_soundMethod = env->GetStaticMethodID(
                g_activityClass, "gameSoundEvent", "(IIIZ)V");
        }
    }
    const char* dir = env->GetStringUTFChars(filesDir, nullptr);
    std::string status = guest::init(
        AAssetManager_fromJava(env, assetManager), dir ? dir : "");
    if (dir) env->ReleaseStringUTFChars(filesDir, dir);
    LOGI("%s", status.c_str());
    drainSound(env);
    return env->NewStringUTF(status.c_str());
}

extern "C" JNIEXPORT void JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeResize(JNIEnv*, jclass,
                                                  jint width, jint height) {
    LOGI("resize %dx%d", width, height);
    guest::resize(width, height);
}

extern "C" JNIEXPORT void JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeRender(JNIEnv* env, jclass) {
    guest::render();
    drainSound(env);
}

extern "C" JNIEXPORT void JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeTouch(JNIEnv*, jclass,
                                                 jint action, jint pointerId, jint x, jint y) {
    guest::touch(action, pointerId, x, y);
}

extern "C" JNIEXPORT void JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativePause(JNIEnv*, jclass) {
    guest::pauseGame();
}

extern "C" JNIEXPORT void JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeResume(JNIEnv*, jclass) {
    guest::resumeGame();
}

extern "C" JNIEXPORT jstring JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeStatus(JNIEnv* env, jclass) {
    return env->NewStringUTF(guest::status().c_str());
}

extern "C" JNIEXPORT void JNICALL
Java_br_zenonia2_pocof6_MainActivity_nativeKey(JNIEnv*, jclass, jint type, jint hal) {
    guest::key(type, hal);
}
