AC_INIT(main.c)
AM_INIT_AUTOMAKE(grab,1.0)

AC_PROG_CC
AC_OPENMP()

AC_ARG_ENABLE([osd-fb-fallback],
	[AS_HELP_STRING([--enable-osd-fb-fallback], [grab the framebuffer when Enigma2 refuses the e2egl OSD capture])],
	[], [enable_osd_fb_fallback=no])
AS_IF([test "x$enable_osd_fb_fallback" = "xyes"],
	[AC_DEFINE([OSD_FB_FALLBACK], [1], [Grab the framebuffer when the e2egl OSD capture is refused])])

AC_OUTPUT(Makefile)
