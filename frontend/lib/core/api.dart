import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../router/app_router.dart';

class Api {
  Api._() {
    // If the server says the login has expired, go back to the login screen.
    dio.interceptors.add(
      InterceptorsWrapper(
        onError: (error, handler) async {
          final isAuthCall = error.requestOptions.path.startsWith('/auth/');

          if (error.response?.statusCode == 401 && !isAuthCall) {
            await setToken(null);
            appRouter.go('/login');
          }

          handler.next(error);
        },
      ),
    );
  }

  static final instance = Api._();

  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://opportunudge.vercel.app',
  );

  static const storage = FlutterSecureStorage();

  final dio = Dio(
    BaseOptions(
      baseUrl: '$baseUrl/api/v1',
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 15),
    ),
  );

  Future<void> setToken(
    String? token, {
    bool rememberMe = true,
  }) async {
    // The Android WhatsApp reader can only see SharedPreferences.
    final prefs = await SharedPreferences.getInstance();

    if (token == null) {
      await prefs.remove('token');
      await storage.delete(key: 'token');
      dio.options.headers.remove('Authorization');
      return;
    }

    dio.options.headers['Authorization'] = 'Bearer $token';
    await prefs.setString('token', token);

    if (rememberMe) {
      await storage.write(key: 'token', value: token);
    } else {
      await storage.delete(key: 'token');
    }
  }

  Future<bool> restore() async {
    final token = await storage.read(key: 'token');

    if (token == null || token.isEmpty) {
      dio.options.headers.remove('Authorization');
      return false;
    }

    dio.options.headers['Authorization'] = 'Bearer $token';
    return true;
  }
}
