
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/api.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen>
    with WidgetsBindingObserver {
  Map? user;

  bool calendarConnected = false;
  bool loadingCalendar = true;
  bool connectingCalendar = false;
  bool checkingCalendar = false;

  bool loadingPreferences = true;
  bool savingPreferences = false;

  final List<String> interests = [
    'AI',
    'Web Development',
    'Data Science',
    'Design',
    'Cybersecurity',
  ];

  final List<String> opportunityCategories = [
    'Internship',
    'Job',
    'Hackathon',
    'Scholarship',
    'Workshop',
    'Other',
  ];

  Set<String> selectedInterests = {};
  List<String> preferredCategories = [];

  bool loadingInterests = true;
  bool savingInterests = false;

  Map<String, dynamic> preferences = {
    'opportunity_alerts': true,
    'deadline_reminders': true,
    'daily_digest': false,
    'quiet_hours_enabled': false,
    'quiet_hours_start': '22:00',
    'quiet_hours_end': '08:00',
  };

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    loadProfile();
    checkCalendarStatus();
    loadPreferences();
    loadInterests();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      checkCalendarStatus();
    }
  }

  Future<void> loadProfile() async {
    try {
      final response = await Api.instance.dio.get('/profile/me');
      if (mounted) setState(() => user = response.data);
    } catch (_) {}
  }

  Future<void> loadInterests() async {
    try {
      final response =
          await Api.instance.dio.get('/profile/interests');

      if (!mounted) return;

      setState(() {
        selectedInterests = Set<String>.from(
          response.data['interests'] ?? [],
        );

        preferredCategories = List<String>.from(
          response.data['preferred_categories'] ?? [],
        );

        loadingInterests = false;
      });
    } catch (_) {
      if (mounted) {
        setState(() => loadingInterests = false);
        showMessage('Could not load your interests.');
      }
    }
  }

  Future<void> saveInterests() async {
    setState(() => savingInterests = true);

    try {
      await Api.instance.dio.put(
        '/profile/interests',
        data: {
          'interests': selectedInterests.toList(),
          'preferred_categories': preferredCategories,
        },
      );

      if (mounted) {
        showMessage('Your interests have been saved.');
      }
    } catch (_) {
      if (mounted) {
        showMessage('Could not save interests. Please try again.');
      }
    } finally {
      if (mounted) {
        setState(() => savingInterests = false);
      }
    }
  }

  Future<void> checkCalendarStatus() async {
    if (checkingCalendar) return;

    checkingCalendar = true;

    try {
      final response =
          await Api.instance.dio.get('/calendar/status');

      if (mounted) {
        setState(() {
          calendarConnected = response.data['connected'] == true;
          loadingCalendar = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => loadingCalendar = false);
    } finally {
      checkingCalendar = false;
    }
  }

  Future<void> loadPreferences() async {
    try {
      final response = await Api.instance.dio
          .get('/profile/notification-preferences');

      if (mounted) {
        setState(() {
          preferences = {
            ...preferences,
            ...Map<String, dynamic>.from(response.data),
          };
          loadingPreferences = false;
        });
      }
    } catch (_) {
      if (mounted) {
        setState(() => loadingPreferences = false);
        showMessage('Could not load notification preferences.');
      }
    }
  }

  Future<void> savePreferences(
    Map<String, dynamic> updatedPreferences,
  ) async {
    setState(() => savingPreferences = true);

    try {
      final response = await Api.instance.dio.put(
        '/profile/notification-preferences',
        data: updatedPreferences,
      );

      if (mounted) {
        setState(() {
          preferences = {
            ...preferences,
            ...Map<String, dynamic>.from(response.data),
          };
        });
        showMessage('Notification preferences saved.');
      }
    } catch (_) {
      if (mounted) {
        showMessage('Could not save preferences. Please try again.');
      }
    } finally {
      if (mounted) setState(() => savingPreferences = false);
    }
  }

  Future<void> connectGoogleCalendar() async {
    setState(() => connectingCalendar = true);

    try {
      final response =
          await Api.instance.dio.get('/calendar/connect');

      final authorizationUrl = response.data['authorization_url'];

      if (authorizationUrl is! String ||
          authorizationUrl.isEmpty) {
        throw Exception(
          'The server did not return a Google authorization URL.',
        );
      }

      final url = Uri.parse(authorizationUrl);

      final opened = await launchUrl(
        url,
        mode: LaunchMode.externalApplication,
      );

      if (!opened && mounted) {
        showMessage('Could not open Google authorization page.');
      } else if (opened && mounted) {
        showMessage(
          'Complete Google sign-in, then return to this app.',
        );
      }
    } catch (e) {
      if (mounted) {
        showMessage('Calendar connection failed: $e');
      }
    } finally {
      if (mounted) setState(() => connectingCalendar = false);
    }
  }

  void showMessage(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Future<void> logout() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Logout'),
        content: const Text('Are you sure you want to logout?'),
        actions: [
          TextButton(
            onPressed: () =>
                Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () =>
                Navigator.pop(dialogContext, true),
            child: const Text('Logout'),
          ),
        ],
      ),
    );

    if (confirmed != true) return;

    await Api.instance.setToken(null);

    if (mounted) {
      context.go('/login');
    }
  }

  TimeOfDay parseTime(String value) {
    final parts = value.split(':');

    return TimeOfDay(
      hour: int.parse(parts[0]),
      minute: int.parse(parts[1]),
    );
  }

  String formatTime(TimeOfDay time) {
    return '${time.hour.toString().padLeft(2, '0')}:'
        '${time.minute.toString().padLeft(2, '0')}';
  }

  Future<void> chooseTime(
    BuildContext dialogContext,
    StateSetter updateDialog,
    Map<String, dynamic> editedPreferences,
    String preferenceKey,
  ) async {
    final selected = await showTimePicker(
      context: dialogContext,
      initialTime: parseTime(
        editedPreferences[preferenceKey] ?? '22:00',
      ),
    );

    if (selected != null) {
      updateDialog(() {
        editedPreferences[preferenceKey] = formatTime(selected);
      });
    }
  }

  Future<void> openNotificationSettings() async {
    if (loadingPreferences) {
      showMessage('Loading notification preferences...');
      return;
    }

    final editedPreferences =
        Map<String, dynamic>.from(preferences);

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (sheetContext) {
        return StatefulBuilder(
          builder: (context, updateDialog) {
            return SafeArea(
              child: Padding(
                padding: EdgeInsets.fromLTRB(
                  20,
                  8,
                  20,
                  MediaQuery.of(context).viewInsets.bottom + 24,
                ),
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        'Notification Preferences',
                        style: Theme.of(context)
                            .textTheme
                            .headlineSmall
                            ?.copyWith(
                              fontWeight: FontWeight.bold,
                            ),
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'Choose which alerts you want to receive.',
                        style: TextStyle(color: Colors.grey),
                      ),
                      const SizedBox(height: 16),

                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        title: const Text('Opportunity alerts'),
                        subtitle: const Text(
                          'Get notified about new opportunities.',
                        ),
                        value: editedPreferences['opportunity_alerts'] as bool,
                        onChanged: (value) {
                          updateDialog(() {
                            editedPreferences['opportunity_alerts'] =
                                value;
                          });
                        },
                      ),

                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        title: const Text('Deadline reminders'),
                        subtitle: const Text(
                          'Receive reminders about upcoming deadlines.',
                        ),
                        value: editedPreferences['deadline_reminders'] as bool,
                        onChanged: (value) {
                          updateDialog(() {
                            editedPreferences['deadline_reminders'] =
                                value;
                          });
                        },
                      ),

                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        title: const Text('Daily digest'),
                        subtitle: const Text(
                          'Receive a daily opportunity summary.',
                        ),
                        value: editedPreferences['daily_digest'] as bool,
                        onChanged: (value) {
                          updateDialog(() {
                            editedPreferences['daily_digest'] = value;
                          });
                        },
                      ),

                      const Divider(height: 28),

                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        title: const Text('Quiet hours'),
                        subtitle: const Text(
                          'Pause notifications during selected hours.',
                        ),
                        value: editedPreferences['quiet_hours_enabled'] as bool,
                        onChanged: (value) {
                          updateDialog(() {
                            editedPreferences['quiet_hours_enabled'] =
                                value;
                          });
                        },
                      ),

                      if (editedPreferences['quiet_hours_enabled'] == true) ...[
                        ListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('Start time'),
                          trailing: Text(
                            editedPreferences['quiet_hours_start'],
                          ),
                          onTap: () => chooseTime(
                            context,
                            updateDialog,
                            editedPreferences,
                            'quiet_hours_start',
                          ),
                        ),
                        ListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('End time'),
                          trailing: Text(
                            editedPreferences['quiet_hours_end'],
                          ),
                          onTap: () => chooseTime(
                            context,
                            updateDialog,
                            editedPreferences,
                            'quiet_hours_end',
                          ),
                        ),
                      ],

                      const SizedBox(height: 16),

                      SizedBox(
                        width: double.infinity,
                        child: FilledButton(
                          onPressed: savingPreferences
                              ? null
                              : () async {
                                  Navigator.pop(sheetContext);
                                  await savePreferences(
                                    editedPreferences,
                                  );
                                },
                          child: savingPreferences
                              ? const CircularProgressIndicator()
                              : const Text('Save Preferences'),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  Widget sectionTitle(String title) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Text(
        title,
        style: Theme.of(context).textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
      ),
    );
  }

  Widget buildInterestsSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        sectionTitle('Your Interests'),

        if (loadingInterests)
          const Center(child: CircularProgressIndicator())
        else ...[
          const Text(
            'Select the areas you are interested in.',
            style: TextStyle(color: Colors.grey),
          ),
          const SizedBox(height: 12),

          Wrap(
            spacing: 8,
            runSpacing: 4,
            children: interests.map((interest) {
              final isSelected =
                  selectedInterests.contains(interest);

              return FilterChip(
                avatar: Icon(
                  Icons.interests_outlined,
                  size: 16,
                  color: isSelected ? null : Colors.grey,
                ),
                label: Text(interest),
                selected: isSelected,
                onSelected: savingInterests
                    ? null
                    : (selected) {
                        setState(() {
                          if (selected) {
                            selectedInterests.add(interest);
                          } else {
                            selectedInterests.remove(interest);
                          }
                        });
                      },
              );
            }).toList(),
          ),

          const SizedBox(height: 20),
          const Text(
            'Opportunity categories',
            style: TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),

          Wrap(
            spacing: 8,
            runSpacing: 4,
            children: opportunityCategories.map((category) {
              final isSelected =
                  preferredCategories.contains(category);

              return FilterChip(
                label: Text(category),
                selected: isSelected,
                onSelected: savingInterests
                    ? null
                    : (selected) {
                        setState(() {
                          if (selected) {
                            preferredCategories.add(category);
                          } else {
                            preferredCategories.remove(category);
                          }
                        });
                      },
              );
            }).toList(),
          ),

          const SizedBox(height: 12),

          SizedBox(
            width: double.infinity,
            child: FilledButton(
              onPressed: savingInterests ? null : saveInterests,
              child: savingInterests
                  ? const CircularProgressIndicator()
                  : const Text('Save Interests'),
            ),
          ),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(
            'Make it yours',
            style: theme.textTheme.titleMedium,
          ),
          const SizedBox(height: 30),

          Text(
            'Profile',
            style: theme.textTheme.headlineMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 24),

          CircleAvatar(
            radius: 38,
            backgroundColor: theme.colorScheme.primaryContainer,
            child: const Icon(Icons.person, size: 40),
          ),
          const SizedBox(height: 12),

          Text(
            user?['full_name'] ?? 'Student',
            style: theme.textTheme.titleLarge,
          ),
          Text(
            user?['email'] ?? '',
            style: const TextStyle(color: Colors.grey),
          ),

          const SizedBox(height: 28),

          buildInterestsSection(),

          const SizedBox(height: 24),

          sectionTitle('Preferences'),

          Card(
            child: ListTile(
              leading: const Icon(Icons.notifications_outlined),
              title: const Text('Notification preferences'),
              subtitle: Text(
                loadingPreferences
                    ? 'Loading settings...'
                    : 'Manage your alerts and quiet hours',
              ),
              trailing: const Icon(
                Icons.arrow_forward_ios,
                size: 16,
              ),
              onTap: loadingPreferences
                  ? null
                  : openNotificationSettings,
            ),
          ),

          const SizedBox(height: 8),

          Card(
            child: ListTile(
              leading: const Icon(Icons.calendar_month_outlined),
              title: const Text('Google Calendar'),
              subtitle: Text(
                loadingCalendar
                    ? 'Checking connection...'
                    : calendarConnected
                        ? 'Connected'
                        : 'Not connected',
              ),
              trailing: loadingCalendar
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                      ),
                    )
                  : calendarConnected
                      ? const Icon(
                          Icons.check_circle,
                          color: Colors.green,
                        )
                      : const Icon(
                          Icons.arrow_forward_ios,
                          size: 16,
                        ),
              onTap: loadingCalendar
                  ? null
                  : calendarConnected
                      ? checkCalendarStatus
                      : connectingCalendar
                          ? null
                          : connectGoogleCalendar,
            ),
          ),

          if (!loadingCalendar && !calendarConnected)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                onPressed: connectingCalendar
                    ? null
                    : connectGoogleCalendar,
                icon: const Icon(Icons.link),
                label: Text(
                  connectingCalendar
                      ? 'Opening Google...'
                      : 'Connect Google Calendar',
                ),
              ),
            ),

          const SizedBox(height: 30),

          Card(
            child: ListTile(
              leading: const Icon(
                Icons.logout,
                color: Colors.red,
              ),
              title: const Text(
                'Logout',
                style: TextStyle(color: Colors.red),
              ),
              subtitle: const Text('Sign out of your account'),
              onTap: logout,
            ),
          ),

          const SizedBox(height: 20),
        ],
      ),
    );
  }
}

