# libchoutes-capture: screen capture for Windows programs, portal + PipeWire.

PREFIX ?= /usr
LIBDIR ?= $(PREFIX)/lib/$(shell $(CC) -print-multiarch)
CFLAGS ?= -O2 -g
CFLAGS += -Wall -Wextra -Wno-unused-parameter -fPIC -Iinclude -Isrc
DEPS = gio-unix-2.0 libpipewire-0.3
DEP_CFLAGS := $(shell pkg-config --cflags $(DEPS))
DEP_LIBS := $(shell pkg-config --libs $(DEPS))

SONAME = libchoutes-capture.so.1
LOGIC = src/match.c src/pixels.c src/tokens.c src/asking.c src/winlist.c
SRCS = $(LOGIC) src/capture.c src/portal.c src/pipewire.c src/windows.c

# choutes-window-share lists the desktop's windows and streams one, for the
# programs allowed to ask (see src/windows.c); KWin gives these two
# interfaces only to the binary its desktop file names
PROTOCOLS ?= /usr/share/plasma-wayland-protocols
WL_PROTOCOLS = plasma-window-management zkde-screencast-unstable-v1
WL_GEN = $(foreach p,$(WL_PROTOCOLS),gen/$(p).c gen/$(p)-client.h)

all: $(SONAME) choutes-capture-probe choutes-window-share

gen/%.c: $(PROTOCOLS)/%.xml
	@mkdir -p gen
	wayland-scanner private-code $< $@

gen/%-client.h: $(PROTOCOLS)/%.xml
	@mkdir -p gen
	wayland-scanner client-header $< $@

choutes-window-share: tools/choutes-window-share.c $(WL_GEN)
	$(CC) $(CFLAGS) -Igen -o $@ $< $(foreach p,$(WL_PROTOCOLS),gen/$(p).c) -lwayland-client

$(SONAME): $(SRCS) include/choutes-capture.h src/private.h src/session.h
	$(CC) $(CFLAGS) $(DEP_CFLAGS) -shared -Wl,-soname,$(SONAME) -Wl,--version-script,src/exports.map \
		-o $@ $(SRCS) $(DEP_LIBS) -lpthread

choutes-capture-probe: tools/choutes-capture-probe.c $(SONAME)
	$(CC) $(CFLAGS) -o $@ $< -L. -l:$(SONAME) -Wl,-rpath,'$$ORIGIN'

test-logic: tests/test-logic.c $(LOGIC) src/private.h
	$(CC) $(CFLAGS) -o $@ tests/test-logic.c $(LOGIC)

check: test-logic
	./test-logic

# a Windows program that asks for the screen like OBS or a screenshot tool
capture-test.exe: tests/windows/capture-test.c
	x86_64-w64-mingw32-gcc -O2 -Wall -o $@ $< -ld3d11 -ldxgi -luser32 -lgdi32 -luuid -ldxguid

install: all
	install -D -m 644 $(SONAME) $(DESTDIR)$(LIBDIR)/$(SONAME)
	install -D -m 755 choutes-capture-probe $(DESTDIR)$(PREFIX)/libexec/choutes/choutes-capture-probe
	install -D -m 644 include/choutes-capture.h $(DESTDIR)$(PREFIX)/include/choutes-capture.h
	install -D -m 755 choutes-window-share $(DESTDIR)$(PREFIX)/lib/choutes/choutes-window-share
	install -D -m 644 tools/choutes-window-share.desktop $(DESTDIR)$(PREFIX)/share/applications/choutes-window-share.desktop

clean:
	rm -rf $(SONAME) choutes-capture-probe choutes-window-share test-logic capture-test.exe gen

.PHONY: all check install clean
