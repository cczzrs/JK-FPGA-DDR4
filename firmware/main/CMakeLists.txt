idf_component_register(SRCS "diagnostic.c"
                       PRIV_REQUIRES esp_hw_support esp_hal_sd esp_driver_parlio
                                     esp_driver_gpio esp_hal_gpio esp_timer esp_app_format app_update spi_flash)
idf_build_get_property(python PYTHON)
set(board_dir "${CMAKE_CURRENT_LIST_DIR}/..")
set(generated "${CMAKE_CURRENT_BINARY_DIR}/board_pins.h")
add_custom_command(OUTPUT "${generated}"
    COMMAND "${python}" "${board_dir}/check_pins.py" --header "${generated}"
    DEPENDS "${board_dir}/check_pins.py" "${board_dir}/esp32s31-pins.csv"
    VERBATIM)
target_sources(${COMPONENT_LIB} PRIVATE "${generated}")
target_include_directories(${COMPONENT_LIB} PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_compile_definitions(${COMPONENT_LIB} PRIVATE JK_DIAGNOSTIC_NAME="${JK_IMAGE}")
if(CONFIG_JK_PARLIO_ECHO)
    if(NOT JK_IMAGE STREQUAL "user" OR NOT CONFIG_FREERTOS_HZ EQUAL 1000)
        message(FATAL_ERROR "PARLIO echo requires the user slot and CONFIG_FREERTOS_HZ=1000")
    endif()
    target_sources(${COMPONENT_LIB} PRIVATE "parlio_echo.c")
endif()
