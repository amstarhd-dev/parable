TARGET = rat_behavior_seed3
CPP_SOURCES = live.cpp behavior.cpp
SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
APP_TYPE = BOOT_NONE
CPP_STANDARD = -std=gnu++17
OPT = -O3
C_INCLUDES += -I.
C_INCLUDES += -I$(LIBDAISY_DIR)/Middlewares/Patched/ST/STM32_USB_Device_Library/Class/CDC/Inc
include $(LIBDAISY_DIR)/core/Makefile
CPPFLAGS += -DREC014_CORRECTION -fno-fast-math -fno-finite-math-only -fstack-usage
$(BUILD_DIR)/live.o: CPPFLAGS += -Os
