
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import '../../core/api.dart';

class ChatDetailScreen extends StatefulWidget {
  final String chatId;

  const ChatDetailScreen({
    super.key,
    required this.chatId,
  });

  @override
  State<ChatDetailScreen> createState() => _ChatDetailScreenState();
}

class _ChatDetailScreenState extends State<ChatDetailScreen> {
  final input = TextEditingController();
  final scrollController = ScrollController();

  List<Map<String, dynamic>> messages = [];

  bool loading = true;
  bool sending = false;
  String? error;

  WebSocketChannel? channel;

  @override
  void initState() {
    super.initState();
    loadMessages();
    connectSocket();
  }

  Future<void> loadMessages() async {
    try {
      final response = await Api.instance.dio.get(
        '/chats/${widget.chatId}/messages',
      );

      if (response.data is! List) {
        throw Exception('Invalid messages response');
      }

      final loaded = (response.data as List)
          .map((message) => Map<String, dynamic>.from(message))
          .toList();

      if (!mounted) return;

      setState(() {
        messages = loaded;
        error = null;
      });

      scrollToBottom();
    } catch (e) {
      if (mounted) {
        setState(() {
          error = 'Could not load messages.';
        });
      }
    } finally {
      if (mounted) {
        setState(() => loading = false);
      }
    }
  }

  Future<void> connectSocket() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString('token');

      if (token == null || token.isEmpty || !mounted) return;

      final baseUri = Uri.parse(
        Api.instance.dio.options.baseUrl,
      );

      final socketUri = baseUri.replace(
        scheme: baseUri.scheme == 'https' ? 'wss' : 'ws',
        path: '${baseUri.path.replaceFirst(RegExp(r'/$'), '')}'
            '/ws/chats/${widget.chatId}',
        queryParameters: {'token': token},
      );

      final socket = WebSocketChannel.connect(socketUri);
      channel = socket;

      socket.stream.listen(
        (event) {
          if (!mounted || event is! String) return;

          try {
            final decoded = jsonDecode(event);

            if (decoded is! Map) return;

            final data = Map<String, dynamic>.from(decoded);

            if (data['type'] == 'message') {
              final message = data['message'] is Map
                  ? Map<String, dynamic>.from(data['message'])
                  : data;

              addMessage(message);
            }
          } catch (_) {
            // Ignore invalid WebSocket events.
          }
        },
        onError: (_) {
          // REST messaging remains available.
        },
        onDone: () {
          // Socket closed; existing messages remain available.
        },
      );
    } catch (_) {
      // Chat can still work through REST API.
    }
  }

  void addMessage(Map<String, dynamic> message) {
    final id = message['id'];

    if (id != null &&
        messages.any((existing) => existing['id'] == id)) {
      return;
    }

    setState(() {
      messages.add(message);
    });

    scrollToBottom();
  }

  void scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !scrollController.hasClients) return;

      scrollController.animateTo(
        scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    });
  }

  Future<void> sendMessage() async {
    final text = input.text.trim();

    if (text.isEmpty || sending) return;

    setState(() => sending = true);

    try {
      final response = await Api.instance.dio.post(
        '/chats/${widget.chatId}/messages',
        data: {'content': text},
      );

      if (!mounted) return;

      if (response.data is Map) {
        addMessage(
          Map<String, dynamic>.from(response.data),
        );
      }

      input.clear();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Message could not be sent. Please try again.'),
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() => sending = false);
      }
    }
  }

  @override
  void dispose() {
    channel?.sink.close();
    input.dispose();
    scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Chat #${widget.chatId}'),
      ),
      body: Column(
        children: [
          Expanded(
            child: loading
                ? const Center(
                    child: CircularProgressIndicator(),
                  )
                : error != null
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(error!),
                            const SizedBox(height: 12),
                            FilledButton(
                              onPressed: loadMessages,
                              child: const Text('Retry'),
                            ),
                          ],
                        ),
                      )
                    : messages.isEmpty
                        ? const Center(
                            child: Text('No messages yet. Start chatting!'),
                          )
                        : ListView.builder(
                            controller: scrollController,
                            padding: const EdgeInsets.all(16),
                            itemCount: messages.length,
                            itemBuilder: (context, index) {
                              final message = messages[index];

                              return Align(
                                alignment: Alignment.centerLeft,
                                child: Container(
                                  margin: const EdgeInsets.only(bottom: 10),
                                  padding: const EdgeInsets.all(13),
                                  constraints: const BoxConstraints(
                                    maxWidth: 300,
                                  ),
                                  decoration: BoxDecoration(
                                    color: Theme.of(context)
                                        .colorScheme
                                        .surfaceContainerHighest,
                                    borderRadius: BorderRadius.circular(16),
                                  ),
                                  child: Text(
                                    message['content']?.toString() ?? '',
                                  ),
                                ),
                              );
                            },
                          ),
          ),

          SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: input,
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => sendMessage(),
                      decoration: const InputDecoration(
                        hintText: 'Message your group',
                        border: OutlineInputBorder(),
                        contentPadding: EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 12,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    onPressed: sending ? null : sendMessage,
                    icon: sending
                        ? const SizedBox(
                            height: 18,
                            width: 18,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                            ),
                          )
                        : const Icon(Icons.send),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

