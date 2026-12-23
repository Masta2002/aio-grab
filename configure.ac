AC_INIT([grab],[2.0])
AC_CONFIG_SRCDIR([main.c])
AM_INIT_AUTOMAKE([foreign])

AC_PROG_CC
AC_OPENMP

AC_ARG_ENABLE([osd-fb-fallback],
	[AS_HELP_STRING([--enable-osd-fb-fallback], [grab the framebuffer when Enigma2 refuses the e2egl OSD capture])],
	[], [enable_osd_fb_fallback=no])
AS_IF([test "x$enable_osd_fb_fallback" = "xyes"],
	[AC_DEFINE([OSD_FB_FALLBACK], [1], [Grab the framebuffer when the e2egl OSD capture is refused])])

AC_ARG_ENABLE([webp],
	[AS_HELP_STRING([--enable-webp], [add -w to produce webp files, needs libwebp])],
	[], [enable_webp=no])
AS_IF([test "x$enable_webp" = "xyes"], [
	AC_CHECK_HEADER([webp/encode.h], [], [AC_MSG_ERROR([webp/encode.h not found])])
	AC_CHECK_LIB([webp], [WebPEncode], [WEBP_LIBS=-lwebp], [AC_MSG_ERROR([libwebp not found])])
	AC_DEFINE([HAVE_WEBP], [1], [Produce webp files with libwebp])
])
AC_SUBST([WEBP_LIBS])

AC_CONFIG_FILES([Makefile])
AC_OUTPUT
