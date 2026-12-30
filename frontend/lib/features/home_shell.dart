import 'package:flutter/material.dart';
import 'chats/chats_screen.dart';
import 'opportunities/opportunities_screen.dart';
import 'calendar/calendar_screen.dart';
import 'profile/profile_screen.dart';
class HomeShell extends StatefulWidget {const HomeShell({super.key});@override State<HomeShell> createState()=>_HomeShellState();}
class _HomeShellState extends State<HomeShell>{int index=0;final pages=const [ChatsScreen(),OpportunitiesScreen(),CalendarScreen(),ProfileScreen()];@override Widget build(BuildContext context)=>Scaffold(body:SafeArea(child:pages[index]),bottomNavigationBar:NavigationBar(selectedIndex:index,onDestinationSelected:(i)=>setState(()=>index=i),destinations:const [NavigationDestination(icon:Icon(Icons.chat_bubble_outline),selectedIcon:Icon(Icons.chat_bubble),label:'Home'),NavigationDestination(icon:Icon(Icons.auto_awesome_outlined),selectedIcon:Icon(Icons.auto_awesome),label:'Opportunities'),NavigationDestination(icon:Icon(Icons.calendar_month_outlined),selectedIcon:Icon(Icons.calendar_month),label:'Calendar'),NavigationDestination(icon:Icon(Icons.person_outline),selectedIcon:Icon(Icons.person),label:'Profile') ]));}
