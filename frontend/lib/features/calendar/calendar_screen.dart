
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/api.dart';

class CalendarScreen extends StatefulWidget {
  const CalendarScreen({super.key});

  @override
  State<CalendarScreen> createState() => _CalendarScreenState();
}

class _CalendarScreenState extends State<CalendarScreen> {
  List<Map<String, dynamic>> events = [];

  bool loading = true;
  String? error;

  @override
  void initState() {
    super.initState();
    loadEvents();
  }

  Future<void> loadEvents() async {
    setState(() {
      loading = true;
      error = null;
    });

    try {
      final response = await Api.instance.dio.get('/calendar/events');

      if (response.data is! List) {
        throw Exception('Invalid calendar response');
      }

      final data = (response.data as List)
          .map((event) => Map<String, dynamic>.from(event))
          .toList();

      if (mounted) {
        setState(() {
          events = data;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          error = 'Could not load calendar events.';
        });
      }
    } finally {
      if (mounted) {
        setState(() => loading = false);
      }
    }
  }

  String formatDeadline(dynamic value) {
    if (value == null) return 'Date not available';

    try {
      final date = DateTime.parse(value.toString()).toLocal();
      return DateFormat('dd MMM yyyy, hh:mm a').format(date);
    } catch (_) {
      return value.toString();
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Stay ahead',
            style: theme.textTheme.titleMedium?.copyWith(
              color: Colors.grey,
            ),
          ),
          Text(
            'Calendar',
            style: theme.textTheme.headlineMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 20),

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
                            const Icon(
                              Icons.cloud_off_outlined,
                              size: 48,
                              color: Colors.grey,
                            ),
                            const SizedBox(height: 12),
                            Text(error!),
                            const SizedBox(height: 12),
                            FilledButton(
                              onPressed: loadEvents,
                              child: const Text('Retry'),
                            ),
                          ],
                        ),
                      )
                    : events.isEmpty
                        ? RefreshIndicator(
                            onRefresh: loadEvents,
                            child: ListView(
                              physics:
                                  const AlwaysScrollableScrollPhysics(),
                              children: const [
                                SizedBox(height: 130),
                                Icon(
                                  Icons.calendar_month_outlined,
                                  size: 52,
                                  color: Colors.grey,
                                ),
                                SizedBox(height: 12),
                                Center(
                                  child: Text('No saved deadlines yet'),
                                ),
                                SizedBox(height: 6),
                                Center(
                                  child: Text(
                                    'Save opportunities to see their deadlines here.',
                                    textAlign: TextAlign.center,
                                    style: TextStyle(color: Colors.grey),
                                  ),
                                ),
                              ],
                            ),
                          )
                        : RefreshIndicator(
                            onRefresh: loadEvents,
                            child: ListView.builder(
                              physics:
                                  const AlwaysScrollableScrollPhysics(),
                              itemCount: events.length,
                              itemBuilder: (context, index) {
                                final event = events[index];

                                return Card(
                                  margin: const EdgeInsets.only(bottom: 12),
                                  child: ListTile(
                                    leading: const Icon(
                                      Icons.event_available,
                                      color: Colors.deepOrange,
                                    ),
                                    title: Text(
                                      event['title']?.toString() ??
                                          'Untitled opportunity',
                                    ),
                                    subtitle: Text(
                                      formatDeadline(event['deadline']),
                                    ),
                                  ),
                                );
                              },
                            ),
                          ),
          ),
        ],
      ),
    );
  }
}

