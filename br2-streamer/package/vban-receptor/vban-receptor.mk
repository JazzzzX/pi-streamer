VBAN_RECEPTOR_VERSION = 2.2.0
VBAN_RECEPTOR_SITE = $(call github,quiniouben,vban,9c3d558bbdb9d971cdddf95dff1abdcb95e94466)
VBAN_RECEPTOR_LICENSE = GPL-3.0+
VBAN_RECEPTOR_LICENSE_FILES = COPYING
VBAN_RECEPTOR_DEPENDENCIES = pulseaudio

# Receiver only. Use PulseAudio's packed S24LE backend (matches VBAN's 3-byte samples).
define VBAN_RECEPTOR_BUILD_CMDS
	cd $(@D)/src && $(TARGET_CC) $(TARGET_CPPFLAGS) $(TARGET_CFLAGS) -DPULSEAUDIO -I. \
		receptor/main.c common/audio.c common/packet.c common/socket.c common/stream.c common/logger.c \
		common/backend/audio_backend.c common/backend/file_backend.c common/backend/pipe_backend.c \
		common/backend/pulseaudio_backend.c $(TARGET_LDFLAGS) -lpulse-simple -lpulse -o vban_receptor
endef

define VBAN_RECEPTOR_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/src/vban_receptor $(TARGET_DIR)/usr/bin/vban_receptor
	$(INSTALL) -D -m 0644 $(@D)/COPYING $(TARGET_DIR)/usr/share/licenses/vban-receptor/COPYING
endef

$(eval $(generic-package))
