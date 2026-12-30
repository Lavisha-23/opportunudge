# Android notification listener integration

This source is prepared for the Flutter Android app, but the current Flutter project does not contain a generated `android/` Gradle project. Run `flutter create --platforms=android .` in `frontend/`, then:

1. Copy `app/src/main/kotlin/com/example/opportunudge/WhatsAppNotificationListener.kt` into the generated app's matching Kotlin package (adjust the package path if your applicationId differs).
2. Merge `AndroidManifest.service-snippet.xml` inside `<application>` in `android/app/src/main/AndroidManifest.xml`.
3. Add OkHttp to `android/app/build.gradle` dependencies: `implementation("com.squareup.okhttp3:okhttp:4.12.0")`.
4. Add a BuildConfig string field in the app Gradle config, e.g. `buildConfigField("String", "OPPORTUNUDGE_API_BASE", "\\\"http://10.0.2.2:8000\\\"")` for emulator testing. For a physical phone, use the computer's LAN IP and ensure both devices share the same network; use HTTPS for production.
5. Add a user-facing Connect WhatsApp button that opens Android's Notification access settings (`Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS`). The user must explicitly enable Opportunudge there.

The listener reads only notification title/text delivered by Android. It does not access WhatsApp's private database, muted chats, disabled notifications, or past messages. Keep message content private and disclose this capture clearly in onboarding/privacy policy.
