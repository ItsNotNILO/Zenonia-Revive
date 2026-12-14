package br.zenonia2.pocof6;

import android.app.Activity;
import android.opengl.GLSurfaceView;
import android.content.res.AssetManager;
import android.os.Bundle;
import android.view.MotionEvent;
import android.util.Log;
import android.view.Window;
import android.view.WindowManager;

import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

public class MainActivity extends Activity {
    private static final String TAG = "Zenonia2Bridge";
    private GLSurfaceView glView;
    private static volatile String initMsg = "init nao chamado";

    // ---- Game sound (original NexusSound/SoundMgr semantics) ----
    // sndID is the number in res/raw/sNNN.ogg; these ids are SFX, the rest BGM.
    private static final java.util.Set<Integer> SFX_IDS = new java.util.HashSet<>(
            java.util.Arrays.asList(1,2,3,4,5,6,7,8,9,10,11,12,13,14,17,18,20,22,
                    33,34,35,36,46,47,48,67));
    private static android.content.Context appContext;
    private static android.media.MediaPlayer bgmPlayer;
    private static boolean bgmWasPlaying;

    private static java.io.File soundFile(int id) throws java.io.IOException {
        String name = String.format(java.util.Locale.US, "s%03d.ogg", id);
        java.io.File dir = new java.io.File(appContext.getFilesDir(), "sound");
        if (!dir.exists()) dir.mkdirs();
        java.io.File out = new java.io.File(dir, name);
        if (!out.exists() || out.length() == 0) {
            java.io.InputStream in = appContext.getAssets().open("game/sound/" + name);
            java.io.FileOutputStream fos = new java.io.FileOutputStream(out);
            byte[] buf = new byte[16384]; int n;
            while ((n = in.read(buf)) > 0) fos.write(buf, 0, n);
            fos.close(); in.close();
        }
        return out;
    }

    // Called from native after each frame. kind: 0=play, 1=stop all, 2=vibrate.
    public static void gameSoundEvent(final int kind, final int id,
                                      final int vol, final boolean loop) {
        // Native calls this on the GL thread; MediaPlayer work goes to main.
        new android.os.Handler(android.os.Looper.getMainLooper()).post(new Runnable() {
            @Override public void run() { handleSoundEvent(kind, id, vol, loop); }
        });
    }

    private static void handleSoundEvent(int kind, int id, int vol, boolean loop) {
        try {
            if (kind == 1) { stopBgm(); return; }
            if (kind == 2) {
                android.os.Vibrator vib = (android.os.Vibrator)
                        appContext.getSystemService(android.content.Context.VIBRATOR_SERVICE);
                if (vib != null && id > 0) vib.vibrate(
                        android.os.VibrationEffect.createOneShot(id,
                                android.os.VibrationEffect.DEFAULT_AMPLITUDE));
                return;
            }
            // Original: setVolume(vol/10); <=0 means sound off.
            int v = vol / 10;
            Log.i(TAG, "sound id=" + id + " vol=" + vol + " loop=" + loop);
            if (v <= 0) return;
            float volume = Math.min(1f, v);
            final android.media.MediaPlayer player = new android.media.MediaPlayer();
            player.setDataSource(soundFile(id).getAbsolutePath());
            player.setLooping(loop);
            player.setVolume(volume, volume);
            if (SFX_IDS.contains(id)) {
                player.setOnCompletionListener(new android.media.MediaPlayer.OnCompletionListener() {
                    @Override public void onCompletion(android.media.MediaPlayer mp) { mp.release(); }
                });
            } else {
                stopBgm();
                bgmPlayer = player;
            }
            player.prepare();
            player.start();
        } catch (Exception e) {
            Log.w(TAG, "sound failed id=" + id, e);
        }
    }

    private static void stopBgm() {
        if (bgmPlayer != null) {
            try { bgmPlayer.stop(); } catch (Exception ignored) {}
            bgmPlayer.release();
            bgmPlayer = null;
        }
        bgmWasPlaying = false;
    }

    static {
        System.loadLibrary("zenonia2bridge");
    }

    private static native String nativeInit(AssetManager assets, String filesDir);
    private static native void nativeResize(int width, int height);
    private static native void nativeRender();
    private static native void nativeTouch(int action, int pointerId, int x, int y);
    private static native void nativePause();
    private static native void nativeResume();
    private static native String nativeStatus();
    private static native void nativeKey(int type, int halCode);

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        appContext = getApplicationContext();
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().setFlags(
                WindowManager.LayoutParams.FLAG_FULLSCREEN,
                WindowManager.LayoutParams.FLAG_FULLSCREEN);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        glView = new GLSurfaceView(this);
        glView.setEGLContextClientVersion(1);
        // Opaque surface: game quad has alpha 0, translucent surface showed
        // the grey window background through it.
        glView.setEGLConfigChooser(8, 8, 8, 0, 16, 0);
        glView.getHolder().setFormat(android.graphics.PixelFormat.OPAQUE);
        glView.setRenderer(new GLSurfaceView.Renderer() {
            @Override
            public void onSurfaceCreated(GL10 gl, EGLConfig config) {
Log.i(TAG, nativeInit(getAssets(), getFilesDir().getAbsolutePath()));
            }

            @Override
            public void onSurfaceChanged(GL10 gl, int width, int height) {
                Log.i(TAG, "surface " + width + "x" + height);
                nativeResize(width, height);
            }

            @Override
            public void onDrawFrame(GL10 gl) {
                nativeRender();
            }
        });
        glView.setOnTouchListener(new android.view.View.OnTouchListener() {
            @Override
            public boolean onTouch(android.view.View view, final MotionEvent event) {
                // Guest emulation is single-threaded: run touch on GL thread.
                final int masked = event.getActionMasked();
                final int idx = event.getActionIndex();
                if (masked == MotionEvent.ACTION_MOVE) {
                    for (int i = 0; i < event.getPointerCount(); i++) {
                        final int pid = event.getPointerId(i);
                        final int x = (int) event.getX(i);
                        final int y = (int) event.getY(i);
                        glView.queueEvent(new Runnable() {
                            @Override public void run() { nativeTouch(2, pid, x, y); }
                        });
                    }
                } else {
                    final int action = masked == MotionEvent.ACTION_POINTER_DOWN ? 0
                        : masked == MotionEvent.ACTION_POINTER_UP ? 1 : masked;
                    final int pid = event.getPointerId(idx);
                    final int x = (int) event.getX(idx);
                    final int y = (int) event.getY(idx);
                    glView.queueEvent(new Runnable() {
                        @Override public void run() { nativeTouch(action, pid, x, y); }
                    });
                }
                return true;
            }
        });
        android.widget.FrameLayout layout = new android.widget.FrameLayout(this);
        layout.addView(glView);
        setContentView(layout);
        // White logo/certification screen waits for a tap; send one.
        glView.postDelayed(new Runnable() {
            @Override public void run() {
                glView.queueEvent(new Runnable() {
                    @Override public void run() {
                        nativeTouch(0, 0, 1356, 610);
                    }
                });
                glView.postDelayed(new Runnable() {
                    @Override public void run() {
                        glView.queueEvent(new Runnable() {
                            @Override public void run() { nativeTouch(1, 0, 1356, 610); }
                        });
                    }
                }, 200);
            }
        }, 1500);
    }

    private void sendBackKey() {
        // HAL key -16 = KEYCODE_BACK in the original getHalKeyCode mapping.
        glView.queueEvent(new Runnable() {
            @Override public void run() { nativeKey(2, -16); }
        });
        glView.postDelayed(new Runnable() {
            @Override public void run() {
                glView.queueEvent(new Runnable() {
                    @Override public void run() { nativeKey(3, -16); }
                });
            }
        }, 200);
    }

    @Override
    public boolean onKeyDown(int keyCode, android.view.KeyEvent event) {
        if (keyCode == android.view.KeyEvent.KEYCODE_BACK) { sendBackKey(); return true; }
        return super.onKeyDown(keyCode, event);
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (bgmPlayer != null && bgmPlayer.isPlaying()) {
            bgmPlayer.pause();
            bgmWasPlaying = true;
        }
        if (glView != null) {
            glView.queueEvent(new Runnable() {
                @Override public void run() { nativePause(); }
            });
            glView.onPause();
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (bgmPlayer != null && bgmWasPlaying) {
            bgmPlayer.start();
            bgmWasPlaying = false;
        }
        if (glView != null) {
            glView.onResume();
            glView.queueEvent(new Runnable() {
                @Override public void run() { nativeResume(); }
            });
        }
    }
}
