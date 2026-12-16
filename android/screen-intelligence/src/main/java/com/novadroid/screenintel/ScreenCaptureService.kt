package com.novadroid.screenintel

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import androidx.core.app.NotificationCompat
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Foreground MediaProjection service for single-shot explicit screenshot capture.
 * Displays an ongoing OS privacy notification whenever active and stops immediately after capture.
 */
class ScreenCaptureService : Service() {

    private var mediaProjection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        ensureNotificationChannel()
        startForeground(NOTIFICATION_ID, buildNotification())

        val resultCode = intent?.getIntExtra(EXTRA_RESULT_CODE, Activity.RESULT_CANCELED)
            ?: Activity.RESULT_CANCELED
        val resultData: Intent? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            intent?.getParcelableExtra(EXTRA_RESULT_DATA, Intent::class.java)
        } else {
            @Suppress("DEPRECATION")
            intent?.getParcelableExtra(EXTRA_RESULT_DATA)
        }

        if (resultCode != Activity.RESULT_OK || resultData == null) {
            _captureState.value = CaptureState.Error("Screen capture permission was not granted.")
            stopSelf()
            return START_NOT_STICKY
        }

        val mgr = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        mediaProjection = mgr.getMediaProjection(resultCode, resultData)
        if (mediaProjection == null) {
            _captureState.value = CaptureState.Error("Unable to initialize MediaProjection session.")
            stopSelf()
            return START_NOT_STICKY
        }

        captureSingleFrame()
        return START_NOT_STICKY
    }

    private fun captureSingleFrame() {
        val metrics = resources.displayMetrics
        val width = metrics.widthPixels.coerceAtLeast(720)
        val height = metrics.heightPixels.coerceAtLeast(1280)
        val density = metrics.densityDpi

        val reader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2)
        imageReader = reader
        val capturedOnce = AtomicBoolean(false)

        virtualDisplay = mediaProjection?.createVirtualDisplay(
            "NovaDroidCapture",
            width,
            height,
            density,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            reader.surface,
            null,
            null
        )

        reader.setOnImageAvailableListener({ r ->
            if (!capturedOnce.compareAndSet(false, true)) return@setOnImageAvailableListener
            val image = r.acquireLatestImage() ?: return@setOnImageAvailableListener
            try {
                val plane = image.planes[0]
                val buffer = plane.buffer
                val pixelStride = plane.pixelStride
                val rowStride = plane.rowStride
                val rowPadding = rowStride - pixelStride * width
                val fullBitmap = Bitmap.createBitmap(
                    width + rowPadding / pixelStride,
                    height,
                    Bitmap.Config.ARGB_8888
                )
                fullBitmap.copyPixelsFromBuffer(buffer)
                val cropped = Bitmap.createBitmap(fullBitmap, 0, 0, width, height)
                fullBitmap.recycle()
                _captureState.value = CaptureState.Captured(cropped)
            } catch (t: Throwable) {
                _captureState.value = CaptureState.Error(t.message ?: "Failed to read captured frame.")
            } finally {
                image.close()
                tearDownProjection()
                stopSelf()
            }
        }, Handler(Looper.getMainLooper()))
    }

    private fun tearDownProjection() {
        virtualDisplay?.release()
        virtualDisplay = null
        imageReader?.close()
        imageReader = null
        mediaProjection?.stop()
        mediaProjection = null
    }

    override fun onDestroy() {
        tearDownProjection()
        super.onDestroy()
    }

    private fun ensureNotificationChannel() {
        val mgr = getSystemService(NotificationManager::class.java) ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            "NovaDroid Screen Capture",
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            description = "Shown transparently while capturing user-authorized screen content."
        }
        mgr.createNotificationChannel(channel)
    }

    private fun buildNotification(): Notification =
        NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setContentTitle("NovaDroid Screen Intelligence")
            .setContentText("Capturing authorized screen frame for on-device OCR...")
            .setOngoing(true)
            .build()

    sealed class CaptureState {
        data object Idle : CaptureState()
        data class Captured(val bitmap: Bitmap) : CaptureState()
        data class Error(val message: String) : CaptureState()
    }

    companion object {
        const val EXTRA_RESULT_CODE = "result_code"
        const val EXTRA_RESULT_DATA = "result_data"
        private const val CHANNEL_ID = "novadroid_screen_capture"
        private const val NOTIFICATION_ID = 4201

        private val _captureState = MutableStateFlow<CaptureState>(CaptureState.Idle)
        val captureState: StateFlow<CaptureState> = _captureState.asStateFlow()

        fun resetState() {
            _captureState.value = CaptureState.Idle
        }
    }
}
