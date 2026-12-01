cmake_minimum_required(VERSION 3.13)
project(mcdc_cfs_experiment C)

set(CMAKE_C_STANDARD 11)

# Seeded mutants are opt-in per module via MUT_<MODULE> macros. Activate a fault
# scenario by passing e.g.:
#   cmake -B build_x -DMUTANTS="MUT_FDIR_FAULT_ISOLATE;MUT_ADCS_SAFE_MODE"
# An empty MUTANTS (default) builds the clean baseline (all logic original).
set(MUTANTS "" CACHE STRING "Semicolon-separated list of mutant macros to activate")
if(MUTANTS)
    add_compile_definitions(${MUTANTS})
endif()

# Include directories
include_directories(${PROJECT_SOURCE_DIR}/include)
include_directories(${PROJECT_SOURCE_DIR}/src)

if (CMAKE_C_COMPILER_ID STREQUAL "GNU")
    add_compile_options(-O0 -g --coverage -fprofile-arcs -ftest-coverage)
    link_libraries(gcov)
endif()

# ======================================================================
# NASA cFS-Inspired LEO Satellite Decision Logic Modules
# ======================================================================

# EPS (Electrical Power System)
add_library(eps_power_mode STATIC src/eps_power_mode.c)
add_library(eps_solar_panel STATIC src/eps_solar_panel.c)

# ADCS (Attitude Determination and Control System)
add_library(adcs_mode_select STATIC src/adcs_mode_select.c)
add_library(adcs_detumble STATIC src/adcs_detumble.c)
add_library(adcs_safe_mode STATIC src/adcs_safe_mode.c)

# CDH (Command and Data Handling)
add_library(cdh_cmd_dispatch STATIC src/cdh_cmd_dispatch.c)
add_library(cdh_watchdog STATIC src/cdh_watchdog.c)
add_library(cdh_memory_scrub STATIC src/cdh_memory_scrub.c)

# COMMS (Communications)
add_library(comm_link_budget STATIC src/comm_link_budget.c)
add_library(comm_packet_router STATIC src/comm_packet_router.c)

# Thermal Control
add_library(thermal_heater STATIC src/thermal_heater.c)
add_library(thermal_radiator STATIC src/thermal_radiator.c)

# OBC (On-Board Computer)
add_library(obc_task_sched STATIC src/obc_task_sched.c)
add_library(obc_health_mon STATIC src/obc_health_mon.c)
add_library(obc_error_handler STATIC src/obc_error_handler.c)

# Navigation
add_library(nav_orbit_prop STATIC src/nav_orbit_prop.c)
add_library(nav_eclipse_pred STATIC src/nav_eclipse_pred.c)

# Payload
add_library(payload_data_mgmt STATIC src/payload_data_mgmt.c)
add_library(payload_imaging STATIC src/payload_imaging.c)

# FDIR (Fault Detection, Isolation, and Recovery)
add_library(fdir_fault_isolate STATIC src/fdir_fault_isolate.c)
add_library(fdir_redundancy STATIC src/fdir_redundancy.c)

# ----------------------------------------------------------------------
# Extended subsystem modules (larger, more realistic flight software set)
# ----------------------------------------------------------------------
add_library(eps_battery_charge STATIC src/eps_battery_charge.c)
add_library(adcs_wheel_desat STATIC src/adcs_wheel_desat.c)
add_library(cdh_time_sync STATIC src/cdh_time_sync.c)
add_library(comm_ground_contact STATIC src/comm_ground_contact.c)
add_library(thermal_louver STATIC src/thermal_louver.c)
add_library(obc_boot_mgr STATIC src/obc_boot_mgr.c)
add_library(nav_gps_proc STATIC src/nav_gps_proc.c)
add_library(payload_compression STATIC src/payload_compression.c)

# Propulsion (PROP) — new subsystem
add_library(prop_thruster_ctrl STATIC src/prop_thruster_ctrl.c)

# ======================================================================
# Inter-Module Dependencies (cFS integration call graph)
# ----------------------------------------------------------------------
# Each module PUBLIC-links the modules whose functions it calls, so the
# per-module test executables pick up the callees transitively. The graph
# is acyclic (leaf utilities -> controllers -> orchestrators).
# ======================================================================
target_link_libraries(comm_packet_router PUBLIC comm_link_budget)
target_link_libraries(eps_solar_panel    PUBLIC adcs_detumble)
target_link_libraries(adcs_safe_mode      PUBLIC fdir_fault_isolate)
target_link_libraries(obc_health_mon      PUBLIC fdir_fault_isolate)
target_link_libraries(thermal_heater      PUBLIC fdir_fault_isolate)
target_link_libraries(thermal_radiator    PUBLIC fdir_fault_isolate)
target_link_libraries(cdh_memory_scrub    PUBLIC fdir_fault_isolate)
target_link_libraries(obc_error_handler   PUBLIC fdir_fault_isolate)
target_link_libraries(nav_orbit_prop      PUBLIC fdir_fault_isolate)
target_link_libraries(cdh_watchdog        PUBLIC fdir_fault_isolate)
target_link_libraries(payload_imaging     PUBLIC eps_power_mode)
target_link_libraries(adcs_mode_select    PUBLIC adcs_safe_mode)
target_link_libraries(payload_data_mgmt   PUBLIC comm_packet_router)
target_link_libraries(cdh_cmd_dispatch    PUBLIC obc_health_mon)
target_link_libraries(obc_task_sched      PUBLIC obc_health_mon)
target_link_libraries(nav_eclipse_pred    PUBLIC eps_solar_panel)

# Extended-module dependencies
target_link_libraries(eps_battery_charge  PUBLIC eps_power_mode)
target_link_libraries(cdh_time_sync       PUBLIC fdir_fault_isolate)
target_link_libraries(comm_ground_contact PUBLIC comm_link_budget)
target_link_libraries(thermal_louver      PUBLIC fdir_fault_isolate)
target_link_libraries(prop_thruster_ctrl  PUBLIC eps_power_mode)
target_link_libraries(fdir_redundancy     PUBLIC obc_error_handler)

# ======================================================================
# MC/DC Test Executables
# ======================================================================

# EPS Tests
add_executable(test_eps_power_mode tests/test_eps_power_mode.c)
target_link_libraries(test_eps_power_mode eps_power_mode)

add_executable(test_eps_solar_panel tests/test_eps_solar_panel.c)
target_link_libraries(test_eps_solar_panel eps_solar_panel)

# ADCS Tests
add_executable(test_adcs_mode_select tests/test_adcs_mode_select.c)
target_link_libraries(test_adcs_mode_select adcs_mode_select)

add_executable(test_adcs_detumble tests/test_adcs_detumble.c)
target_link_libraries(test_adcs_detumble adcs_detumble)

add_executable(test_adcs_safe_mode tests/test_adcs_safe_mode.c)
target_link_libraries(test_adcs_safe_mode adcs_safe_mode)

# CDH Tests
add_executable(test_cdh_cmd_dispatch tests/test_cdh_cmd_dispatch.c)
target_link_libraries(test_cdh_cmd_dispatch cdh_cmd_dispatch)

add_executable(test_cdh_watchdog tests/test_cdh_watchdog.c)
target_link_libraries(test_cdh_watchdog cdh_watchdog)

add_executable(test_cdh_memory_scrub tests/test_cdh_memory_scrub.c)
target_link_libraries(test_cdh_memory_scrub cdh_memory_scrub)

# COMMS Tests
add_executable(test_comm_link_budget tests/test_comm_link_budget.c)
target_link_libraries(test_comm_link_budget comm_link_budget)

add_executable(test_comm_packet_router tests/test_comm_packet_router.c)
target_link_libraries(test_comm_packet_router comm_packet_router)

# Thermal Tests
add_executable(test_thermal_heater tests/test_thermal_heater.c)
target_link_libraries(test_thermal_heater thermal_heater)

add_executable(test_thermal_radiator tests/test_thermal_radiator.c)
target_link_libraries(test_thermal_radiator thermal_radiator)

# OBC Tests
add_executable(test_obc_task_sched tests/test_obc_task_sched.c)
target_link_libraries(test_obc_task_sched obc_task_sched)

add_executable(test_obc_health_mon tests/test_obc_health_mon.c)
target_link_libraries(test_obc_health_mon obc_health_mon)

add_executable(test_obc_error_handler tests/test_obc_error_handler.c)
target_link_libraries(test_obc_error_handler obc_error_handler)

# Navigation Tests
add_executable(test_nav_orbit_prop tests/test_nav_orbit_prop.c)
target_link_libraries(test_nav_orbit_prop nav_orbit_prop)

add_executable(test_nav_eclipse_pred tests/test_nav_eclipse_pred.c)
target_link_libraries(test_nav_eclipse_pred nav_eclipse_pred)

# Payload Tests
add_executable(test_payload_data_mgmt tests/test_payload_data_mgmt.c)
target_link_libraries(test_payload_data_mgmt payload_data_mgmt)

add_executable(test_payload_imaging tests/test_payload_imaging.c)
target_link_libraries(test_payload_imaging payload_imaging)

# FDIR Tests
add_executable(test_fdir_fault_isolate tests/test_fdir_fault_isolate.c)
target_link_libraries(test_fdir_fault_isolate fdir_fault_isolate)

add_executable(test_fdir_redundancy tests/test_fdir_redundancy.c)
target_link_libraries(test_fdir_redundancy fdir_redundancy)

# ======================================================================
# Extended Module Tests
# ======================================================================
add_executable(test_eps_battery_charge tests/test_eps_battery_charge.c)
target_link_libraries(test_eps_battery_charge eps_battery_charge)

add_executable(test_adcs_wheel_desat tests/test_adcs_wheel_desat.c)
target_link_libraries(test_adcs_wheel_desat adcs_wheel_desat)

add_executable(test_cdh_time_sync tests/test_cdh_time_sync.c)
target_link_libraries(test_cdh_time_sync cdh_time_sync)

add_executable(test_comm_ground_contact tests/test_comm_ground_contact.c)
target_link_libraries(test_comm_ground_contact comm_ground_contact)

add_executable(test_thermal_louver tests/test_thermal_louver.c)
target_link_libraries(test_thermal_louver thermal_louver)

add_executable(test_obc_boot_mgr tests/test_obc_boot_mgr.c)
target_link_libraries(test_obc_boot_mgr obc_boot_mgr)

add_executable(test_nav_gps_proc tests/test_nav_gps_proc.c)
target_link_libraries(test_nav_gps_proc nav_gps_proc)

add_executable(test_payload_compression tests/test_payload_compression.c)
target_link_libraries(test_payload_compression payload_compression)

add_executable(test_prop_thruster_ctrl tests/test_prop_thruster_ctrl.c)
target_link_libraries(test_prop_thruster_ctrl prop_thruster_ctrl)
