
package com.example.opportunudge

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import android.content.SharedPreferences
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Call
import okhttp3.Callback
import okhttp3.Response
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

/** Captures only WhatsApp notifications delivered by Android. */
class WhatsAppNotificationListener : NotificationListenerService() {

    private val client = OkHttpClient.Builder()
        .callTimeout(15, TimeUnit.SECONDS)
        .build()

    private val jsonType = "application/json; charset=utf-8".toMediaType()

    override fun onNotificationPosted(sbn: StatusBarNotification) {

        if (sbn.packageName != "com.whatsapp" &&
            sbn.packageName != "com.whatsapp.w4b"
        ) return

        val extras = sbn.notification.extras ?: return

        val title = extras.getCharSequence(Notification.EXTRA_TITLE)
            ?.toString().orEmpty()

        val text = extras.getCharSequence(Notification.EXTRA_BIG_TEXT)
            ?.toString()
            ?: extras.getCharSequence(Notification.EXTRA_TEXT)
                ?.toString().orEmpty()

        if (text.isBlank()) return

        val prefs: SharedPreferences = getSharedPreferences(
            "FlutterSharedPreferences",
            MODE_PRIVATE
        )

        val token = prefs.getString("flutter.token", null) ?: return

        val payload = JSONObject()
            .put("package_name", sbn.packageName)
            .put("title", title)
            .put("text", text)
            .put(
                "posted_at",
                java.time.Instant.ofEpochMilli(sbn.postTime).toString()
            )

        val request = Request.Builder()
            .url(
                BuildConfig.OPPORTUNUDGE_API_BASE +
                    "/api/v1/integrations/android/notifications"
            )
            .header("Authorization", "Bearer $token")
            .post(payload.toString().toRequestBody(jsonType))
            .build()

        client.newCall(request).enqueue(object : Callback {

            override fun onFailure(call: Call, e: IOException) {
                android.util.Log.e(
                    "Opportunudge",
                    "Notification upload failed",
                    e
                )
            }

            override fun onResponse(call: Call, response: Response) {
                response.use {
                    android.util.Log.d(
                        "Opportunudge",
                        "Notification upload status: ${it.code}"
                    )
                }
            }
        })
    }
}
