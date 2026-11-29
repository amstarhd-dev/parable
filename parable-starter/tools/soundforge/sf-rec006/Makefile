TARGET = klon_structure
CPP_SOURCES = live.cpp klon_graybox.cpp variants.cpp structured.cpp structure.cpp
SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
APP_TYPE = BOOT_NONE
CPP_STANDARD = -std=gnu++17
OPT = -O3
C_INCLUDES += -I$(LIBDAISY_DIR)/Middlewares/Patched/ST/STM32_USB_Device_Library/Class/CDC/Inc
include $(LIBDAISY_DIR)/core/Makefile
CPPFLAGS += -fno-fast-math -fno-finite-math-only -fstack-usage
