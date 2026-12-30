
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/app.dart';
import 'core/api.dart';
import 'router/app_router.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  final hasSession = await Api.instance.restore();

  configureRouter(hasSession: hasSession);

  runApp(
    const ProviderScope(
      child: OpportunudgeApp(),
    ),
  );
}

