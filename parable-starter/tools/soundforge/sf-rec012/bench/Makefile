TARGET = ts808_seed3
CPP_SOURCES = live.cpp port.cpp port_anchor.cpp
SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
APP_TYPE = BOOT_NONE
CPP_STANDARD = -std=gnu++17
OPT = -O3
C_INCLUDES += -I. -I$(TS_SOURCE)/src
C_INCLUDES += -I$(LIBDAISY_DIR)/Middlewares/Patched/ST/STM32_USB_Device_Library/Class/CDC/Inc
include $(LIBDAISY_DIR)/core/Makefile
CPPFLAGS += -fno-fast-math -fno-finite-math-only -fstack-usage -DTS_PORT_CASCADE
# The SF-010 Newton/linear stamping routines run only during stopped preparation.
$(BUILD_DIR)/port_anchor.o: CPPFLAGS += -Os
$(BUILD_DIR)/live.o: CPPFLAGS += -Os
