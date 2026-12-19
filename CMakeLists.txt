cmake_minimum_required(VERSION 3.16)
project(DeskToy VERSION 0.4.0 LANGUAGES CXX RC)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(DeskToy WIN32
    src/main.cpp
    src/pet_window.cpp
    src/assets.cpp
    src/state.cpp
    src/util.cpp
    res/app.rc
)

target_include_directories(DeskToy PRIVATE src)
target_compile_definitions(DeskToy PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)
target_link_libraries(DeskToy PRIVATE gdiplus gdi32 user32 shell32 ole32 comctl32 shlwapi)

file(GLOB_RECURSE DESKTOY_ART
    "${CMAKE_SOURCE_DIR}/assets/frames/*.png"
    "${CMAKE_SOURCE_DIR}/assets/icon.ico")
set_property(SOURCE res/app.rc PROPERTY OBJECT_DEPENDS ${DESKTOY_ART})

if(MINGW)
    target_compile_options(DeskToy PRIVATE -Wall -Wextra -Wno-unused-parameter
                                            -O2 -ffunction-sections -fdata-sections)
    target_link_options(DeskToy PRIVATE
        -static
        -static-libgcc
        -static-libstdc++
        -Wl,--gc-sections
        -s
    )
    set(CMAKE_RC_FLAGS "${CMAKE_RC_FLAGS} -I${CMAKE_SOURCE_DIR}/src -I${CMAKE_SOURCE_DIR}")
elseif(MSVC)
    target_compile_options(DeskToy PRIVATE /W4 /utf-8)
    set(CMAKE_RC_FLAGS "${CMAKE_RC_FLAGS} /I${CMAKE_SOURCE_DIR}/src /I${CMAKE_SOURCE_DIR}")
endif()

add_custom_command(TARGET DeskToy POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_directory
            "${CMAKE_SOURCE_DIR}/assets/frames"
            "$<TARGET_FILE_DIR:DeskToy>/assets/frames"
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_SOURCE_DIR}/assets/icon.ico"
            "$<TARGET_FILE_DIR:DeskToy>/assets/icon.ico"
    COMMENT "Copying replaceable assets next to DeskToy.exe"
)

install(TARGETS DeskToy RUNTIME DESTINATION .)
install(DIRECTORY assets/frames DESTINATION assets)
