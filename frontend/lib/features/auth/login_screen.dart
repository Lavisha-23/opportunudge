
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:dio/dio.dart';

import '../../core/api.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final email = TextEditingController();
  final password = TextEditingController();
  final name = TextEditingController();

  bool loading = false;
  bool signup = false;
  bool showPassword = false;
  bool rememberMe = false;

  String? error;

  static const navy = Color(0xFF172B4D);
  static const background = Color(0xFFF7F8FA);
  static const border = Color(0xFFDCE1E8);

  Future<void> submit() async {
    FocusScope.of(context).unfocus();

    if (email.text.trim().isEmpty || password.text.isEmpty) {
      setState(() {
        error = 'Please enter your email and password.';
      });
      return;
    }

    if (signup && name.text.trim().isEmpty) {
      setState(() {
        error = 'Please enter your full name.';
      });
      return;
    }

    setState(() {
      loading = true;
      error = null;
    });

    try {
      // REGISTER
      if (signup) {
        await Api.instance.dio.post(
          '/auth/register',
          data: {
            'email': email.text.trim(),
            'full_name': name.text.trim(),
            'password': password.text,
          },
        );
      }

      // LOGIN
      final response = await Api.instance.dio.post(
        '/auth/login',
        data: {
          'username': email.text.trim(),
          'password': password.text,
        },
        options: Options(
          contentType: Headers.formUrlEncodedContentType,
        ),
      );

      // VALIDATE RESPONSE
      final token = response.data['access_token'];

      if (token == null || token.toString().isEmpty) {
        throw Exception('Access token missing from response.');
      }

      // SAVE TOKEN
      await Api.instance.setToken(
        token.toString(),
        rememberMe: rememberMe,
      );

      // NAVIGATE
      if (mounted) {
        context.go('/');
      }
    } on DioException catch (e) {
      debugPrint('AUTH STATUS: ${e.response?.statusCode}');
      debugPrint('AUTH RESPONSE: ${e.response?.data}');
      debugPrint('AUTH TYPE: ${e.type}');
      debugPrint('AUTH MESSAGE: ${e.message}');

      if (mounted) {
        setState(() {
          final status = e.response?.statusCode;

          if (status == 401) {
            error = 'Incorrect email or password.';
          } else if (status == 409) {
            error = 'Account already exists. Please sign in.';
          } else if (status == 422) {
            error = 'Invalid details. Please check your inputs.';
          } else if (status != null) {
            error = 'Server error ($status). Please try again.';
          } else {
            error = 'Unable to connect to server.';
          }
        });
      }
    } catch (e) {
      debugPrint('AUTH UNEXPECTED ERROR: $e');

      if (mounted) {
        setState(() {
          error = 'Something went wrong. Please try again.';
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          loading = false;
        });
      }
    }
  }

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    name.dispose();
    super.dispose();
  }

  InputDecoration fieldDecoration({
    required String label,
    required IconData icon,
    Widget? suffix,
  }) {
    return InputDecoration(
      labelText: label,
      prefixIcon: Icon(
        icon,
        color: const Color(0xFF68758A),
      ),
      suffixIcon: suffix,
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(
        horizontal: 16,
        vertical: 18,
      ),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(7),
        borderSide: const BorderSide(color: border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(7),
        borderSide: const BorderSide(color: border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(7),
        borderSide: const BorderSide(
          color: navy,
          width: 1.5,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: background,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(
              horizontal: 24,
              vertical: 32,
            ),
            child: ConstrainedBox(
              constraints: const BoxConstraints(
                maxWidth: 410,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    width: 54,
                    height: 54,
                    decoration: BoxDecoration(
                      color: navy,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(
                      Icons.bolt,
                      color: Colors.white,
                      size: 30,
                    ),
                  ),

                  const SizedBox(height: 28),

                  const Text(
                    'Welcome to Opportunudge',
                    style: TextStyle(
                      fontSize: 26,
                      fontWeight: FontWeight.w700,
                      color: navy,
                      letterSpacing: -0.5,
                    ),
                  ),

                  const SizedBox(height: 9),

                  const Text(
                    'Stay informed. Never miss an opportunity.',
                    style: TextStyle(
                      fontSize: 14,
                      color: Color(0xFF68758A),
                    ),
                  ),

                  const SizedBox(height: 34),

                  Text(
                    signup
                        ? 'Create your account'
                        : 'Sign in to your account',
                    style: const TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF273449),
                    ),
                  ),

                  const SizedBox(height: 20),

                  if (signup) ...[
                    TextField(
                      controller: name,
                      enabled: !loading,
                      textCapitalization: TextCapitalization.words,
                      decoration: fieldDecoration(
                        label: 'Full name',
                        icon: Icons.person_outline,
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],

                  TextField(
                    controller: email,
                    enabled: !loading,
                    keyboardType: TextInputType.emailAddress,
                    autocorrect: false,
                    decoration: fieldDecoration(
                      label: 'Email address',
                      icon: Icons.mail_outline,
                    ),
                  ),

                  const SizedBox(height: 16),

                  TextField(
                    controller: password,
                    enabled: !loading,
                    obscureText: !showPassword,
                    decoration: fieldDecoration(
                      label: 'Password',
                      icon: Icons.lock_outline,
                      suffix: IconButton(
                        tooltip: showPassword
                            ? 'Hide password'
                            : 'Show password',
                        onPressed: loading
                            ? null
                            : () {
                                setState(() {
                                  showPassword = !showPassword;
                                });
                              },
                        icon: Icon(
                          showPassword
                              ? Icons.visibility_off_outlined
                              : Icons.visibility_outlined,
                          color: const Color(0xFF68758A),
                        ),
                      ),
                    ),
                  ),

                  const SizedBox(height: 10),

                  CheckboxListTile(
                    value: rememberMe,
                    onChanged: loading
                        ? null
                        : (value) {
                            setState(() {
                              rememberMe = value ?? false;
                            });
                          },
                    title: const Text(
                      'Remember Me',
                      style: TextStyle(
                        fontSize: 14,
                        color: Color(0xFF273449),
                      ),
                    ),
                    activeColor: navy,
                    contentPadding: EdgeInsets.zero,
                    controlAffinity:
                        ListTileControlAffinity.leading,
                  ),

                  if (error != null) ...[
                    const SizedBox(height: 14),
                    Text(
                      error!,
                      style: const TextStyle(
                        color: Color(0xFFB42318),
                        fontSize: 13,
                      ),
                    ),
                  ],

                  const SizedBox(height: 24),

                  SizedBox(
                    width: double.infinity,
                    height: 50,
                    child: FilledButton(
                      onPressed: loading ? null : submit,
                      style: FilledButton.styleFrom(
                        backgroundColor: navy,
                        foregroundColor: Colors.white,
                        disabledBackgroundColor:
                            const Color(0xFF8793A5),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(7),
                        ),
                        elevation: 0,
                      ),
                      child: loading
                          ? const SizedBox(
                              height: 21,
                              width: 21,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : Text(
                              signup
                                  ? 'Create account'
                                  : 'Sign in',
                              style: const TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                    ),
                  ),

                  const SizedBox(height: 14),

                  Center(
                    child: TextButton(
                      onPressed: loading
                          ? null
                          : () {
                              setState(() {
                                signup = !signup;
                                error = null;
                                showPassword = false;
                              });
                            },
                      child: Text(
                        signup
                            ? 'Already have an account? Sign in'
                            : 'New here? Create an account',
                        style: const TextStyle(
                          color: navy,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

