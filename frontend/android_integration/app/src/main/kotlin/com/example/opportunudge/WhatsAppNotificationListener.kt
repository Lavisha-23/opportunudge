package com.example.opportunudge

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import android.content.SharedPreferences
import org.json.JSONObject
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit

/** Captures WhatsApp notifications Android delivers; it cannot read muted/disabled notifications or history. */
class WhatsAppNotificationListener : NotificationListenerService() {
    private val client = OkHttpClient.Builder().callTimeout(15, TimeUnit.SECONDS).build()
    private val jsonType = "application/json; charset=utf-8".toMediaType()

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        if (sbn.packageName != "com.whatsapp" && sbn.packageName != "com.whatsapp.w4b") return
        val extras = sbn.notification.extras ?: return
        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val text = extras.getCharSequence(Notification.EXTRA_BIG_TEXT)?.toString()
            ?: extras.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        if (text.isBlank()) return

        val prefs: SharedPreferences = getSharedPreferences("FlutterSharedPreferences", MODE_PRIVATE)
        val token = prefs.getString("flutter.token", null) ?: return
        val payload = JSONObject().put("package_name", sbn.packageName)
            .put("title", title).put("text", text)
            .put("posted_at", java.time.Instant.ofEpochMilli(sbn.postTime).toString())
        val request = Request.Builder()
            .url(BuildConfig.OPPORTUNUDGE_API_BASE + "/api/v1/integrations/android/notifications")
            .header("Authorization", "Bearer $token")
            .post(payload.toString().toRequestBody(jsonType)).build()
        client.newCall(request).execute().close()
    }
}
