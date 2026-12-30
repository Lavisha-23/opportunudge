import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../router/app_router.dart';
class OpportunudgeApp extends ConsumerWidget { const OpportunudgeApp({super.key});
 @override Widget build(BuildContext context,WidgetRef ref)=>MaterialApp.router(title:'Opportunudge',debugShowCheckedModeBanner:false,theme:ThemeData(colorScheme:ColorScheme.fromSeed(seedColor:const Color(0xFF5367D5),brightness:Brightness.light),useMaterial3:true,textTheme:GoogleFonts.interTextTheme(),scaffoldBackgroundColor:const Color(0xFFF7F8FC),cardTheme:const CardThemeData(elevation:0,color:Colors.white,margin:EdgeInsets.zero)),routerConfig:appRouter);
}
