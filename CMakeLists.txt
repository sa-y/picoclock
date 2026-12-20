# Generated Cmake Pico project file

cmake_minimum_required(VERSION 3.13)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Initialise pico_sdk from installed location
# (note this can come from environment, CMake cache etc)

# == DO NOT EDIT THE FOLLOWING LINES for the Raspberry Pi Pico VS Code Extension to work ==
if(WIN32)
    set(USERHOME $ENV{USERPROFILE})
else()
    set(USERHOME $ENV{HOME})
endif()
set(sdkVersion 2.3.1)
set(toolchainVersion 15_2_Rel1)
set(picotoolVersion 2.3.1)
set(picoVscode ${USERHOME}/.pico-sdk/cmake/pico-vscode.cmake)
if (EXISTS ${picoVscode})
    include(${picoVscode})
endif()
# ====================================================================================
set(PICO_BOARD pico_w CACHE STRING "Board type")

# Pull in Raspberry Pi Pico SDK (must be before project)
include(pico_sdk_import.cmake)

project(picoclock C CXX ASM)

# Initialise the Raspberry Pi Pico SDK
pico_sdk_init()

# Add executable. Default name is the project name, version 0.1

add_executable(picoclock
        src/main.c
        src/epd_ssd1680.c
        src/graphics.c
        src/ntp_client.c
        src/power_mgmt.c
        src/runtime_config.c
)

pico_set_program_name(picoclock "picoclock")
pico_set_program_version(picoclock "0.1")

# Modify the below lines to enable/disable output over UART/USB
pico_enable_stdio_uart(picoclock 0)
pico_enable_stdio_usb(picoclock 0)

# Add the standard library to the build
target_link_libraries(picoclock
        pico_stdlib)

# Add the standard include files to the build
target_include_directories(picoclock PRIVATE
        ${CMAKE_CURRENT_LIST_DIR}
        ${CMAKE_CURRENT_LIST_DIR}/src
)

# Add any user requested libraries
target_link_libraries(picoclock
        hardware_spi
        hardware_rtc
        pico_cyw43_arch_lwip_threadsafe_background
        )

pico_add_extra_outputs(picoclock)

