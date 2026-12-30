import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../core/api.dart';

class OpportunityDetailScreen extends StatefulWidget {
  final String id;

  const OpportunityDetailScreen({
    super.key,
    required this.id,
  });

  @override
  State<OpportunityDetailScreen> createState() =>
      _OpportunityDetailScreenState();
}

class _OpportunityDetailScreenState
    extends State<OpportunityDetailScreen> {
  Map<String, dynamic>? item;

  bool loading = true;
  bool saving = false;
  bool ignoring = false;
  bool creatingReminder = false;

  int repeatMinutes = 1440;
  bool addingToCalendar = false;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    setState(() => loading = true);

    try {
      final response = await Api.instance.dio.get(
        '/opportunities/${widget.id}',
      );

      if (response.data is Map) {
        item = Map<String, dynamic>.from(response.data);
      } else {
        throw Exception('Invalid opportunity response');
      }
    } catch (e) {
      if (mounted) {
        showMessage('Could not load opportunity details.');
      }
    } finally {
      if (mounted) {
        setState(() => loading = false);
      }
    }
  }

  void showMessage(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Future<void> toggleSave() async {
    if (saving || item == null) return;

    final wasSaved = item!['saved'] == true;

    setState(() => saving = true);

    try {
      await Api.instance.dio.request(
        '/opportunities/${widget.id}/save',
        options: Options(
          method: wasSaved ? 'DELETE' : 'POST',
        ),
      );

      if (!mounted) return;

      setState(() {
        item!['saved'] = !wasSaved;
      });

      showMessage(
        wasSaved ? 'Opportunity unsaved' : 'Opportunity saved',
      );
    } catch (e) {
      if (mounted) {
        showMessage('Could not update saved status.');
      }
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  Future<void> toggleIgnore() async {
    if (ignoring || item == null) return;

    final wasIgnored = item!['ignored'] == true;

    setState(() => ignoring = true);

    try {
      await Api.instance.dio.request(
        '/opportunities/${widget.id}/ignore',
        options: Options(
          method: wasIgnored ? 'DELETE' : 'POST',
        ),
      );

      if (!mounted) return;

      setState(() {
        item!['ignored'] = !wasIgnored;
      });

      showMessage(
        wasIgnored
            ? 'Opportunity restored'
            : 'Opportunity ignored',
      );
    } catch (e) {
      if (mounted) {
        showMessage('Could not update ignore status.');
      }
    } finally {
      if (mounted) setState(() => ignoring = false);
    }
  }

  Future<void> addToCalendar() async {
    setState(() => addingToCalendar = true);

    try {
      await Api.instance.dio.post('/calendar/events/${widget.id}');

      if (mounted) showMessage('Deadline added to Google Calendar.');
    } on DioException catch (e) {
      final data = e.response?.data;
      final detail = data is Map ? data['detail'] : null;

      if (mounted) {
        showMessage(
          detail?.toString() ?? 'Could not add to Google Calendar.',
        );
      }
    } finally {
      if (mounted) setState(() => addingToCalendar = false);
    }
  }

  String dateTimeWithOffset(DateTime dateTime) {
    final offset = dateTime.timeZoneOffset;
    final sign = offset.isNegative ? '-' : '+';
    final hours = offset.inHours.abs().toString().padLeft(2, '0');
    final minutes = (offset.inMinutes.abs() % 60)
        .toString()
        .padLeft(2, '0');

    final local = dateTime.toIso8601String();

    return '$local$sign$hours:$minutes';
  }

  Future<void> createReminder() async {
    if (creatingReminder) return;

    final now = DateTime.now();

    final selectedDate = await showDatePicker(
      context: context,
      initialDate: now.add(const Duration(days: 1)),
      firstDate: now,
      lastDate: now.add(const Duration(days: 365)),
    );

    if (selectedDate == null || !mounted) return;

    final selectedTime = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(
        now.add(const Duration(hours: 1)),
      ),
    );

    if (selectedTime == null || !mounted) return;

    final reminderDateTime = DateTime(
      selectedDate.year,
      selectedDate.month,
      selectedDate.day,
      selectedTime.hour,
      selectedTime.minute,
    );

    if (!reminderDateTime.isAfter(DateTime.now())) {
      showMessage('Please select a future date and time.');
      return;
    }

    setState(() => creatingReminder = true);

    try {
      await Api.instance.dio.post(
        '/opportunities/${widget.id}/reminders',
        data: {
          'remind_at': dateTimeWithOffset(reminderDateTime),
          'repeat_minutes': repeatMinutes,
        },
      );

      if (mounted) {
        showMessage('Reminder created successfully!');
      }
    } catch (e) {
      if (mounted) {
        showMessage('Could not create reminder. Please try again.');
      }
    } finally {
      if (mounted) {
        setState(() => creatingReminder = false);
      }
    }
  }

  Future<void> copyApplicationLink() async {
  final link = item?['application_link']?.toString();

  if (link == null || link.isEmpty) {
    showMessage('Application link unavailable.');
    return;
  }

  final uri = Uri.tryParse(link);

  if (uri == null ||
      (uri.scheme != 'https' && uri.scheme != 'http')) {
    showMessage('Invalid application link.');
    return;
  }

  try {
    final opened = await launchUrl(
      uri,
      mode: LaunchMode.externalApplication,
    );

    if (!opened && mounted) {
      showMessage('Could not open application link.');
    }
  } catch (e) {
    if (mounted) {
      showMessage('Could not open application link.');
    }
  }
}

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Opportunity details'),
        actions: [
          IconButton(
            onPressed: loading ? null : load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : item == null
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Text('Opportunity unavailable'),
                      const SizedBox(height: 12),
                      FilledButton(
                        onPressed: load,
                        child: const Text('Retry'),
                      ),
                    ],
                  ),
                )
              : ListView(
                  padding: const EdgeInsets.all(20),
                  children: [
                    Text(
                      item!['category']?.toString() ?? 'Opportunity',
                      style: TextStyle(
                        color: theme.colorScheme.primary,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 10),

                    Text(
                      item!['title']?.toString() ?? '',
                      style: theme.textTheme.headlineSmall?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 18),

                    Text(
                      item!['description']?.toString() ??
                          'No description available.',
                    ),
                    const SizedBox(height: 18),

                    _detail(
                      Icons.event,
                      'Deadline',
                      item!['deadline']?.toString() ?? 'Not specified',
                    ),
                    _detail(
                      Icons.business,
                      'Organizer',
                      item!['organizer']?.toString() ?? 'Not specified',
                    ),
                    _detail(
                      Icons.location_on_outlined,
                      'Location',
                      item!['location']?.toString() ?? 'Not specified',
                    ),
                    _detail(
                      Icons.verified_user_outlined,
                      'Eligibility',
                      item!['eligibility']?.toString() ??
                          'See application details',
                    ),

                    const SizedBox(height: 12),

                    if (item!['application_link'] != null &&
                        item!['application_link'].toString().isNotEmpty)
                      OutlinedButton.icon(
                        onPressed: copyApplicationLink,
                        icon: const Icon(Icons.copy),
                        label: const Text('Open application link'),
                      ),

                    const SizedBox(height: 20),

                    FilledButton.icon(
                      onPressed: saving ? null : toggleSave,
                      icon: saving
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                              ),
                            )
                          : Icon(
                              item!['saved'] == true
                                  ? Icons.bookmark
                                  : Icons.bookmark_add_outlined,
                            ),
                      label: Text(
                        item!['saved'] == true
                            ? 'Unsave opportunity'
                            : 'Save opportunity',
                      ),
                    ),

                    const SizedBox(height: 10),

                    OutlinedButton.icon(
                      onPressed: ignoring ? null : toggleIgnore,
                      icon: const Icon(Icons.visibility_off_outlined),
                      label: Text(
                        item!['ignored'] == true
                            ? 'Restore opportunity'
                            : 'Ignore opportunity',
                      ),
                    ),

                    const SizedBox(height: 10),

                    if (item!['deadline'] != null)
                      OutlinedButton.icon(
                        onPressed: addingToCalendar ? null : addToCalendar,
                        icon: const Icon(Icons.event_available),
                        label: Text(
                          addingToCalendar
                              ? 'Adding...'
                              : 'Add to Google Calendar',
                        ),
                      ),

                    const SizedBox(height: 20),

                    Text(
                      'Reminder settings',
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                    ),

                    const SizedBox(height: 10),

                    DropdownButtonFormField<int>(
                      initialValue: repeatMinutes,
                      decoration: const InputDecoration(
                        labelText: 'Repeat reminder',
                        border: OutlineInputBorder(),
                      ),
                      items: const [
                        DropdownMenuItem(
                          value: 60,
                          child: Text('Every 1 hour'),
                        ),
                        DropdownMenuItem(
                          value: 360,
                          child: Text('Every 6 hours'),
                        ),
                        DropdownMenuItem(
                          value: 720,
                          child: Text('Every 12 hours'),
                        ),
                        DropdownMenuItem(
                          value: 1440,
                          child: Text('Every 24 hours'),
                        ),
                        DropdownMenuItem(
                          value: 2880,
                          child: Text('Every 2 days'),
                        ),
                        DropdownMenuItem(
                          value: 10080,
                          child: Text('Every 7 days'),
                        ),
                      ],
                      onChanged: (value) {
                        if (value != null) {
                          setState(() => repeatMinutes = value);
                        }
                      },
                    ),

                    const SizedBox(height: 12),

                    FilledButton.tonalIcon(
                      onPressed:
                          creatingReminder ? null : createReminder,
                      icon: creatingReminder
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                              ),
                            )
                          : const Icon(
                              Icons.notifications_active_outlined,
                            ),
                      label: const Text('Set reminder'),
                    ),
                  ],
                ),
    );
  }

  Widget _detail(IconData icon, String label, String value) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Icon(icon),
      title: Text(label),
      subtitle: Text(value),
    );
  }
}

