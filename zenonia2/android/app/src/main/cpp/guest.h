#pragma once
#include <string>
#include <vector>

struct AAssetManager;

namespace guest {

// Loads libzenonia2.so (ARM32) from assets/game/libzenonia2.so into a
// Unicorn guest, wires imports/JNI/GLES bridges and calls the game's
// JNI_OnLoad + InitializeJNIGlobalRef + NativeInit. Returns a status line.
std::string init(AAssetManager* assets, const std::string& filesDir);
void resize(int width, int height);
void render();
void touch(int action, int pointerId, int x, int y);
void key(int type, int halCode);
void pauseGame();
void resumeGame();
bool ready();

// Sound/vibration requests the game made through its Java callbacks
// (OnSoundPlay/OnStopSound/OnVibrate), queued during emulation and
// drained by the bridge after each frame. kind: 0=play, 1=stop, 2=vibrate.
struct SoundEvent { int kind; int id; int vol; int loop; };
std::vector<SoundEvent> drainSoundEvents();
std::string status();

}  // namespace guest
