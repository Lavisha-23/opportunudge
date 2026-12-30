
import 'package:go_router/go_router.dart';

import '../features/auth/login_screen.dart';
import '../features/home_shell.dart';
import '../features/chats/chat_detail_screen.dart';
import '../features/opportunities/opportunity_detail_screen.dart';

late final GoRouter appRouter;

void configureRouter({required bool hasSession}) {
  appRouter = GoRouter(
    initialLocation: hasSession ? '/' : '/login',
    routes: [
      GoRoute(
        path: '/login',
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: '/',
        builder: (context, state) => const HomeShell(),
      ),
      GoRoute(
        path: '/chat/:id',
        builder: (context, state) => ChatDetailScreen(
          chatId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        path: '/opportunity/:id',
        builder: (context, state) => OpportunityDetailScreen(
          id: state.pathParameters['id']!,
        ),
      ),
    ],
  );
}

