/*
 * Test environment for grab without a receiver. The CI links it into the
 * test binary with -Wl,--wrap=...:
 *   - /proc/fb, /proc/stb/..., /dev/fb..., /dev/mem, /dev/dvb/... come from $GRAB_TEST_ROOT
 *   - the framebuffer is a file, FBIOGET_* answers with $GRAB_TEST_FB (WxH, 32 bit)
 *   - TCP connections are refused and noted in $GRAB_TEST_ROOT/connect.log
 */
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>

FILE *__real_fopen(const char *path, const char *mode);
int __real_open(const char *path, int flags, ...);
int __real_ioctl(int fd, unsigned long request, ...);
int __real_connect(int fd, const struct sockaddr *addr, socklen_t len);

FILE *__wrap_fopen(const char *path, const char *mode);
int __wrap_open(const char *path, int flags, ...);
int __wrap_ioctl(int fd, unsigned long request, ...);
int __wrap_connect(int fd, const struct sockaddr *addr, socklen_t len);

static const char *map_path(const char *path, char *buf, size_t len)
{
	static const char *const prefixes[] = {"/proc/fb", "/proc/stb/", "/dev/fb", "/dev/mem", "/dev/dvb/"};
	const char *root = getenv("GRAB_TEST_ROOT");
	size_t i;

	for (i = 0; root && i < sizeof(prefixes) / sizeof(prefixes[0]); i++)
	{
		if (!strncmp(path, prefixes[i], strlen(prefixes[i])))
		{
			snprintf(buf, len, "%s%s", root, path);
			return buf;
		}
	}
	return path;
}

FILE *__wrap_fopen(const char *path, const char *mode)
{
	char buf[512];
	return __real_fopen(map_path(path, buf, sizeof(buf)), mode);
}

int __wrap_open(const char *path, int flags, ...)
{
	char buf[512];
	int mode = 0;

	if (flags & O_CREAT)
	{
		va_list ap;
		va_start(ap, flags);
		mode = va_arg(ap, int);
		va_end(ap);
	}
	return __real_open(map_path(path, buf, sizeof(buf)), flags, mode);
}

int __wrap_ioctl(int fd, unsigned long request, ...)
{
	const char *size = getenv("GRAB_TEST_FB");
	unsigned int width = 0, height = 0;
	va_list ap;
	void *arg;

	va_start(ap, request);
	arg = va_arg(ap, void *);
	va_end(ap);

	if (request != FBIOGET_FSCREENINFO && request != FBIOGET_VSCREENINFO)
		return __real_ioctl(fd, request, arg);

	if (!size || sscanf(size, "%ux%u", &width, &height) != 2)
	{
		errno = ENODEV;
		return -1;
	}
	if (request == FBIOGET_FSCREENINFO)
	{
		struct fb_fix_screeninfo *fix = arg;
		memset(fix, 0, sizeof(*fix));
		fix->line_length = width * 4;
		fix->smem_len = width * height * 4;
	}
	else
	{
		struct fb_var_screeninfo *var = arg;
		memset(var, 0, sizeof(*var));
		var->xres = var->xres_virtual = width;
		var->yres = var->yres_virtual = height;
		var->bits_per_pixel = 32;
	}
	return 0;
}

int __wrap_connect(int fd, const struct sockaddr *addr, socklen_t len)
{
	const char *root = getenv("GRAB_TEST_ROOT");

	if (addr->sa_family == AF_INET && root)
	{
		char buf[512];
		FILE *log;
		snprintf(buf, sizeof(buf), "%s/connect.log", root);
		log = __real_fopen(buf, "a");
		if (log)
		{
			fputs("tcp\n", log);
			fclose(log);
		}
		errno = ECONNREFUSED;
		return -1;
	}
	return __real_connect(fd, addr, len);
}
