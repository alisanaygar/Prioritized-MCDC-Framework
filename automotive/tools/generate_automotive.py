"""Generate the 30-module automotive subject program from one specification.

Every module is an ISO 26262-rated decision function exercised by test-drive
maneuvers. The spec below is the single source of truth; this script emits

    automotive/include/<module>.h        prototypes
    automotive/src/<module>.c            decision logic + candidate mutants
    automotive/tests/test_<module>.c     MC/DC vectors with expected outputs
    automotive/CMakeLists.txt
    automotive/data/module_catalog.csv   ASIL, subsystem, maneuver, duration

Expected outputs come from the clean (unmutated) implementation, compiled with
gcc and run once (golden-reference oracle). The script also asserts the vector
layout the depth control relies on: vector j is the first vector that reaches
decision j and returns branch code j, so negating decision j is first exposed by
vector j (fault depth j).

Mutants: decision k of module M is negated when the build defines MUT_<M>=k
(see MUT_DECISION in auto_types.h). One integer macro per module, so at most one
active mutant per module by construction.

Usage:
    python automotive/tools/generate_automotive.py
"""

from __future__ import annotations

import csv
import subprocess
import tempfile
from pathlib import Path

AUTO = Path(__file__).resolve().parent.parent
UNITS_PER_MIN = 150     # workload units per test-drive minute (~1.5 ms host time)


def M(name, asil, subsystem, function, minutes, standard, params, decisions,
      nominal, vectors, pre=(), calls=()):
    return dict(name=name, asil=asil, subsystem=subsystem, function=function,
                minutes=minutes, standard=standard, params=params, pre=list(pre),
                decisions=decisions, nominal=nominal, vectors=vectors, calls=list(calls))


# Each module: decisions are (condition, comment); branch j returns code j, the
# final else returns len(decisions). vectors = K triggers (vector j fires decision
# j first) followed by the nominal drive and extra MC/DC vectors.
SPEC = [
    M("brk_abs_slip_ctrl", "D", "Braking", "Anti-lock braking wheel-slip control", 6,
      "ISO 14512 split-mu straight-line braking",
      ["veh_speed_kph", "wheel_speed_kph", "brake_press_bar", "mu_est_pct", "sensor_ok"],
      [("sensor_ok == 0", "wheel-speed sensor fault: ABS passive"),
       ("veh_speed_kph < 7", "below ABS cut-in speed"),
       ("brake_press_bar < 5", "no brake demand"),
       ("slip_pct > 35 && mu_est_pct < 30", "deep slip on low mu: dump pressure"),
       ("slip_pct > 20", "slip above threshold: hold pressure"),
       ("slip_pct < 5 && brake_press_bar > 80", "stable at high demand: reapply"),
       ("mu_est_pct > 80 && slip_pct > 10", "high mu: cautious hold")],
      dict(veh_speed_kph=80, wheel_speed_kph=72, brake_press_bar=40, mu_est_pct=60, sensor_ok=1),
      [("Wheel-speed sensor unplugged, 60 km/h stop", dict(sensor_ok=0)),
       ("Creep to standstill below 7 km/h", dict(veh_speed_kph=5, wheel_speed_kph=5)),
       ("Coast-down, no pedal", dict(brake_press_bar=2)),
       ("Split-mu ice patch, 80 km/h full stop", dict(wheel_speed_kph=40, mu_est_pct=20)),
       ("Wet asphalt panic stop", dict(wheel_speed_kph=60)),
       ("Dry asphalt full stop, 100 bar", dict(wheel_speed_kph=78, brake_press_bar=100)),
       ("High-mu track, moderate slip", dict(mu_est_pct=90, wheel_speed_kph=70)),
       ("Nominal 80 km/h service braking", {}),
       ("Deep slip on medium mu", dict(wheel_speed_kph=40, mu_est_pct=50)),
       ("Stable slip, moderate pedal", dict(wheel_speed_kph=78)),
       ("High-mu track, low slip", dict(mu_est_pct=90, wheel_speed_kph=76))],
      pre=["int32_t slip_pct = 0;",
           "if (veh_speed_kph > 0) { slip_pct = ((veh_speed_kph - wheel_speed_kph) * 100) / veh_speed_kph; }"]),

    M("brk_ebd_distribution", "C", "Braking", "Electronic brake-force distribution", 5,
      "UN R13-H laden / unladen braking",
      ["front_slip_pct", "rear_slip_pct", "decel_pct_g", "load_kg", "abs_active"],
      [("abs_active != 0", "ABS has authority"),
       ("decel_pct_g < 10", "light braking: no redistribution"),
       ("rear_slip_pct > front_slip_pct + 8 && load_kg < 200", "unladen rear lock risk: limit rear"),
       ("rear_slip_pct > front_slip_pct + 8", "laden: hold rear pressure"),
       ("decel_pct_g > 80 && load_kg > 400", "heavy laden emergency: raise rear share"),
       ("front_slip_pct > 15", "front-limited: shift to rear"),
       ("rear_slip_pct < 2 && decel_pct_g > 50", "rear axle under-used")],
      dict(front_slip_pct=5, rear_slip_pct=6, decel_pct_g=40, load_kg=300, abs_active=0),
      [("Panic stop with ABS active", dict(abs_active=1)),
       ("Light deceleration in traffic", dict(decel_pct_g=5)),
       ("Unladen van, 0.6 g stop", dict(rear_slip_pct=20, load_kg=100)),
       ("Laden van, rear slip rising", dict(rear_slip_pct=20)),
       ("Fully laden emergency stop", dict(decel_pct_g=90, load_kg=500)),
       ("Front-limited wet stop", dict(front_slip_pct=20)),
       ("Rear axle under-used, 0.6 g", dict(rear_slip_pct=1, decel_pct_g=60)),
       ("Nominal half-laden stop", {}),
       ("Laden emergency, light load", dict(decel_pct_g=90, load_kg=300)),
       ("Rear low slip, light braking", dict(rear_slip_pct=1, decel_pct_g=30))]),

    M("brk_epb_hold", "C", "Braking", "Electric parking brake apply / release", 4,
      "Hill hold on 20% grade, dynamic apply at 30 km/h",
      ["grade_pct", "veh_speed_kph", "switch_req", "driver_door_open", "throttle_pct", "clamp_kn"],
      [("switch_req == 2 && veh_speed_kph > 5", "dynamic emergency apply via ESC"),
       ("switch_req == 1 && veh_speed_kph <= 5", "static apply"),
       ("driver_door_open != 0 && veh_speed_kph < 2", "auto apply: driver leaving"),
       ("throttle_pct > 20 && clamp_kn > 0", "drive-away release"),
       ("grade_pct > 15 && clamp_kn < 12", "re-clamp on steep grade"),
       ("switch_req == 3", "manual release"),
       ("clamp_kn > 0 && grade_pct < 2 && veh_speed_kph == 0", "hold on flat ground")],
      dict(grade_pct=5, veh_speed_kph=20, switch_req=0, driver_door_open=0, throttle_pct=10, clamp_kn=0),
      [("Dynamic EPB pull at 30 km/h", dict(switch_req=2)),
       ("Static apply at standstill", dict(switch_req=1, veh_speed_kph=0)),
       ("Driver door opens at standstill", dict(driver_door_open=1, veh_speed_kph=0)),
       ("Drive-away on grade", dict(throttle_pct=30, clamp_kn=10)),
       ("Parked on 20% grade, low clamp", dict(grade_pct=20, clamp_kn=8)),
       ("Manual release request", dict(switch_req=3)),
       ("Held on flat ground", dict(clamp_kn=10, grade_pct=0, veh_speed_kph=0)),
       ("Nominal urban drive", {}),
       ("EPB pull at walking pace", dict(switch_req=2, veh_speed_kph=4)),
       ("Door opens while rolling", dict(driver_door_open=1, veh_speed_kph=10)),
       ("Steep grade, full clamp", dict(grade_pct=20, clamp_kn=15))]),

    M("brk_hill_start_assist", "B", "Braking", "Hill-start assist rollback prevention", 3,
      "Hill start on 12% grade",
      ["grade_pct", "brake_released_ms", "gear_dir", "engine_torque_nm", "veh_speed_kph"],
      [("veh_speed_kph > 3", "inactive while moving"),
       ("gear_dir == 0", "neutral: no assist"),
       ("grade_pct < 3 && grade_pct > -3", "flat road"),
       ("brake_released_ms > 2000", "hold timeout: release"),
       ("engine_torque_nm > 150 || (engine_torque_nm > 80 && grade_pct < 8)", "torque sufficient: release"),
       ("gear_dir == 1 && grade_pct < 0", "forward downhill: no rollback risk")],
      dict(grade_pct=12, brake_released_ms=500, gear_dir=1, engine_torque_nm=50, veh_speed_kph=0),
      [("Rolling start at 10 km/h", dict(veh_speed_kph=10)),
       ("Neutral on grade", dict(gear_dir=0)),
       ("Flat car park start", dict(grade_pct=1)),
       ("Driver hesitates > 2 s", dict(brake_released_ms=3000)),
       ("Full-throttle hill start", dict(engine_torque_nm=200)),
       ("Forward start facing downhill", dict(grade_pct=-10)),
       ("Nominal 12% hill start", {}),
       ("Moderate torque on gentle slope", dict(engine_torque_nm=100, grade_pct=5)),
       ("Moderate torque on 12% grade", dict(engine_torque_nm=100)),
       ("Reverse start facing downhill", dict(grade_pct=-10, gear_dir=2))]),

    M("stb_esc_yaw_ctrl", "D", "Stability", "Electronic stability yaw control", 8,
      "UN R140 / FMVSS 126 sine with dwell, 80 km/h",
      ["veh_speed_kph", "yaw_rate_err", "lat_acc_mg", "steer_angle_deg", "esc_off_req"],
      [("esc_off_req != 0 && veh_speed_kph < 50", "ESC off accepted"),
       ("abs_state <= 1", "ABS reports low speed or fault: ESC passive"),
       ("yaw_rate_err > 40 && lat_acc_mg > 600", "oversteer: brake outer front"),
       ("yaw_rate_err < -40 && lat_acc_mg > 600", "understeer: brake inner rear"),
       ("yaw_rate_err > 20 || yaw_rate_err < -20", "moderate yaw error: torque reduction"),
       ("steer_angle_deg > 270 && veh_speed_kph > 60", "large steer at speed: prefill"),
       ("lat_acc_mg > 900", "near the friction limit: monitor")],
      dict(veh_speed_kph=80, yaw_rate_err=0, lat_acc_mg=200, steer_angle_deg=30, esc_off_req=0),
      [("ESC-off button in car park", dict(esc_off_req=1, veh_speed_kph=30)),
       ("Manoeuvring at 5 km/h", dict(veh_speed_kph=5)),
       ("Sine with dwell, oversteer", dict(yaw_rate_err=50, lat_acc_mg=700)),
       ("Sine with dwell, understeer", dict(yaw_rate_err=-50, lat_acc_mg=700)),
       ("Lane change, moderate yaw error", dict(yaw_rate_err=30)),
       ("Steering robot 300 deg at 80 km/h", dict(steer_angle_deg=300)),
       ("Steady-state circle near limit", dict(lat_acc_mg=950)),
       ("Nominal 80 km/h cruise", {}),
       ("ESC-off request on motorway", dict(esc_off_req=1)),
       ("Oversteer on low lateral grip", dict(yaw_rate_err=50, lat_acc_mg=400)),
       ("Understeer on low lateral grip", dict(yaw_rate_err=-50, lat_acc_mg=400)),
       ("Large steer at low speed", dict(steer_angle_deg=300, veh_speed_kph=40))],
      pre=["int32_t abs_state = brk_abs_slip_ctrl(veh_speed_kph, veh_speed_kph - 4, 30, 60, 1);"],
      calls=["brk_abs_slip_ctrl"]),

    M("stb_tcs_traction", "B", "Stability", "Traction control", 5,
      "Split-mu acceleration from standstill",
      ["drive_slip_pct", "veh_speed_kph", "throttle_pct", "mu_split", "tcs_off"],
      [("tcs_off != 0", "TCS switched off"),
       ("throttle_pct < 5", "no drive demand"),
       ("drive_slip_pct > 30 && veh_speed_kph < 20", "launch spin: torque cut + brake"),
       ("drive_slip_pct > 15 && mu_split != 0", "split-mu: brake the spinning wheel"),
       ("drive_slip_pct > 15", "torque reduction"),
       ("veh_speed_kph > 120 && drive_slip_pct > 5", "high-speed slip: gentle cut")],
      dict(drive_slip_pct=3, veh_speed_kph=50, throttle_pct=40, mu_split=0, tcs_off=0),
      [("TCS off on snow", dict(tcs_off=1)),
       ("Coasting on snow", dict(throttle_pct=2)),
       ("Full-throttle launch on ice", dict(drive_slip_pct=40, veh_speed_kph=10)),
       ("Split-mu acceleration", dict(drive_slip_pct=20, mu_split=1)),
       ("Wet-road acceleration", dict(drive_slip_pct=20)),
       ("Motorway aquaplaning onset", dict(veh_speed_kph=130, drive_slip_pct=8)),
       ("Nominal acceleration", {}),
       ("High slip at speed", dict(drive_slip_pct=40)),
       ("Split-mu low slip", dict(mu_split=1, drive_slip_pct=10)),
       ("Motorway low slip", dict(veh_speed_kph=130))]),

    M("stb_rollover_mitig", "C", "Stability", "Rollover mitigation", 10,
      "NHTSA fishhook, 56-80 km/h",
      ["roll_rate_dps", "lat_acc_mg", "veh_speed_kph", "ssf_x100", "load_kg"],
      [("veh_speed_kph < 20", "inactive at low speed"),
       ("roll_index > 1200 && roll_rate_dps > 25", "imminent: full brake outer front"),
       ("roll_index > 1000", "high roll index: torque cut + brake"),
       ("lat_acc_mg > 700 && load_kg > 400", "laden high lateral: precharge"),
       ("roll_rate_dps > 30", "fast roll: warn"),
       ("roll_index > 800 && veh_speed_kph > 80", "elevated at high speed: prefill"),
       ("ssf_x100 < 110 && lat_acc_mg > 500", "top-heavy configuration: monitor")],
      dict(roll_rate_dps=5, lat_acc_mg=300, veh_speed_kph=60, ssf_x100=120, load_kg=200),
      [("Parking-lot turn", dict(veh_speed_kph=10)),
       ("Fishhook 80 km/h, fast roll", dict(lat_acc_mg=1400, roll_rate_dps=30)),
       ("Fishhook 72 km/h", dict(lat_acc_mg=1300)),
       ("Laden double lane change", dict(lat_acc_mg=750, load_kg=500)),
       ("Curb trip, fast roll", dict(roll_rate_dps=35)),
       ("Motorway sweeper 90 km/h", dict(lat_acc_mg=1000, veh_speed_kph=90)),
       ("Roof-box SUV, brisk turn", dict(ssf_x100=100, lat_acc_mg=600)),
       ("Nominal 60 km/h curve", {}),
       ("High index, slow roll", dict(lat_acc_mg=1400)),
       ("Laden low lateral", dict(load_kg=500, lat_acc_mg=650)),
       ("Elevated index at 70 km/h", dict(lat_acc_mg=1000, veh_speed_kph=70))],
      pre=["int32_t roll_index = (lat_acc_mg * 100) / (ssf_x100 + 1) + roll_rate_dps * 2;"]),

    M("str_eps_assist", "D", "Steering", "Electric power steering assist", 6,
      "ISO 7401 step steer, 80 km/h",
      ["driver_torque_cnm", "veh_speed_kph", "motor_temp_c", "steer_rate_dps", "sensor_ok"],
      [("sensor_ok == 0", "torque sensor fault: safe ramp-down"),
       ("motor_temp_c > 140", "thermal shutdown"),
       ("motor_temp_c > 110 && driver_torque_cnm > 300", "thermal derate"),
       ("veh_speed_kph < 10 && driver_torque_cnm > 200", "parking: full assist"),
       ("veh_speed_kph > 100", "high speed: low assist"),
       ("steer_rate_dps > 360 && driver_torque_cnm > 400", "evasive steer: boost"),
       ("driver_torque_cnm < 20 && driver_torque_cnm > -20", "deadband: return to centre"),
       ("driver_torque_cnm < -20", "left assist")],
      dict(driver_torque_cnm=100, veh_speed_kph=50, motor_temp_c=60, steer_rate_dps=50, sensor_ok=1),
      [("Torque sensor disconnected", dict(sensor_ok=0)),
       ("Repeated parking cycles, motor 150 C", dict(motor_temp_c=150)),
       ("Hot motor, heavy steering", dict(motor_temp_c=120, driver_torque_cnm=350)),
       ("Parallel parking full lock", dict(veh_speed_kph=5, driver_torque_cnm=250)),
       ("Motorway 120 km/h lane change", dict(veh_speed_kph=120)),
       ("Evasive step steer", dict(steer_rate_dps=400, driver_torque_cnm=450)),
       ("Straight-line hands-light", dict(driver_torque_cnm=0)),
       ("Left-hand bend", dict(driver_torque_cnm=-100)),
       ("Nominal right-hand bend", {}),
       ("Hot motor, light steering", dict(motor_temp_c=120)),
       ("Slow speed, light steering", dict(veh_speed_kph=5)),
       ("Fast steer, light torque", dict(steer_rate_dps=400))]),

    M("str_steer_torque_limit", "D", "Steering", "Steering overlay torque limiter", 7,
      "ISO 4138 steady-state circular, 40 m radius",
      ["req_torque_cnm", "veh_speed_kph", "lka_active", "driver_hands_on", "lat_acc_mg", "motor_temp_c"],
      [("eps_mode <= 2", "EPS faulted or derated: inhibit overlay"),
       ("lka_active != 0 && driver_hands_on == 0", "hands-off: limit and warn"),
       ("req_torque_cnm > 600 || req_torque_cnm < -600", "clamp to maximum"),
       ("lat_acc_mg > 500 && lka_active != 0", "high lateral with LKA: reduce"),
       ("eps_mode == 4 && req_torque_cnm > 150", "high-speed limit"),
       ("veh_speed_kph < 5 && req_torque_cnm > 300", "standstill limit"),
       ("eps_mode == 6", "deadband pass-through")],
      dict(req_torque_cnm=100, veh_speed_kph=50, lka_active=0, driver_hands_on=1, lat_acc_mg=200, motor_temp_c=60),
      [("EPS thermal shutdown on circle", dict(motor_temp_c=150)),
       ("Hands-off with LKA engaged", dict(lka_active=1, driver_hands_on=0)),
       ("Overlay request 7 Nm", dict(req_torque_cnm=700)),
       ("LKA on 40 m circle", dict(lat_acc_mg=600, lka_active=1)),
       ("Motorway overlay request", dict(veh_speed_kph=120, req_torque_cnm=200)),
       ("Standstill overlay request", dict(veh_speed_kph=3, req_torque_cnm=400)),
       ("Centred wheel, no request", dict(req_torque_cnm=0)),
       ("Nominal overlay", {}),
       ("Left clamp request", dict(req_torque_cnm=-700)),
       ("LKA, low lateral", dict(lka_active=1)),
       ("Motorway small request", dict(veh_speed_kph=120, req_torque_cnm=100))],
      pre=["int32_t eps_mode = str_eps_assist(req_torque_cnm, veh_speed_kph, motor_temp_c, 50, 1);"],
      calls=["str_eps_assist"]),

    M("adas_fcw_warning", "B", "ADAS", "Forward collision warning", 6,
      "Euro NCAP AEB CCRm warning timing",
      ["speed_kph", "ttc_ms", "driver_attn_pct", "obj_conf_pct"],
      [("obj_conf_pct < 50", "no confirmed target"),
       ("speed_kph < 10", "below operating speed"),
       ("ttc_ms < 1200", "imminent: haptic + acoustic"),
       ("ttc_ms < 2000 && driver_attn_pct < 50", "distracted driver: early warning"),
       ("ttc_ms < 2000", "acoustic warning"),
       ("ttc_ms < 3000 && speed_kph > 100", "high-speed pre-warning")],
      dict(speed_kph=60, ttc_ms=5000, driver_attn_pct=80, obj_conf_pct=90),
      [("Ghost target, low confidence", dict(obj_conf_pct=30)),
       ("Queue creep at 5 km/h", dict(speed_kph=5)),
       ("CCRm 50 km/h late phase", dict(ttc_ms=1000)),
       ("CCRm with distracted driver", dict(ttc_ms=1500, driver_attn_pct=30)),
       ("CCRm 50 km/h warning phase", dict(ttc_ms=1500)),
       ("Motorway approach 120 km/h", dict(ttc_ms=2500, speed_kph=120)),
       ("Nominal following", {}),
       ("Attentive driver, medium TTC", dict(ttc_ms=2500, driver_attn_pct=30)),
       ("Urban medium TTC", dict(ttc_ms=2500))]),

    M("adas_aeb_decision", "D", "ADAS", "Autonomous emergency braking decision", 9,
      "Euro NCAP AEB Car-to-Car Rear (CCRs / CCRm / CCRb)",
      ["speed_kph", "ttc_ms", "obj_conf_pct", "driver_brake", "sensor_ok", "overlap_pct"],
      [("sensor_ok == 0", "radar/camera fault: AEB unavailable"),
       ("driver_brake > 0 && ttc_ms > 600", "driver braking: brake assist only"),
       ("fcw <= 1", "no target or below speed"),
       ("ttc_ms < 600 && overlap_pct >= 25", "full autonomous braking"),
       ("ttc_ms < 1000 && obj_conf_pct > 80", "partial braking 0.4 g"),
       ("fcw == 2", "prefill + warning"),
       ("overlap_pct < 25 && ttc_ms < 1500", "small overlap: evasive steer support")],
      dict(speed_kph=50, ttc_ms=5000, obj_conf_pct=90, driver_brake=0, sensor_ok=1, overlap_pct=100),
      [("Radar blocked by snow", dict(sensor_ok=0)),
       ("CCRs with driver braking", dict(driver_brake=1)),
       ("Soft target low confidence", dict(obj_conf_pct=30)),
       ("CCRs 50 km/h, 100% overlap", dict(ttc_ms=500)),
       ("CCRm 50 km/h late phase", dict(ttc_ms=800)),
       ("CCRb, uncertain target", dict(ttc_ms=1100, obj_conf_pct=75)),
       ("CCRs 20% overlap", dict(overlap_pct=20, ttc_ms=1400)),
       ("Nominal following", {}),
       ("Late driver braking", dict(driver_brake=1, ttc_ms=500)),
       ("CCRs 20% overlap, imminent", dict(ttc_ms=500, overlap_pct=20)),
       ("CCRm, low confidence late", dict(ttc_ms=800, obj_conf_pct=75)),
       ("Offset target, far", dict(overlap_pct=20))],
      pre=["int32_t fcw = adas_fcw_warning(speed_kph, ttc_ms, 80, obj_conf_pct);"],
      calls=["adas_fcw_warning"]),

    M("adas_acc_speed", "B", "ADAS", "Adaptive cruise control", 12,
      "ISO 15622 ACC cut-in and stop-and-go",
      ["set_speed_kph", "veh_speed_kph", "gap_m", "lead_rel_kph", "cut_in", "driver_override"],
      [("driver_override != 0", "driver override: suspend"),
       ("veh_speed_kph < 30 && gap_m < 5", "stop-and-go hold"),
       ("cut_in != 0 && gap_m < safe_gap / 2", "cut-in: hard deceleration"),
       ("gap_m < safe_gap && lead_rel_kph < -10", "closing fast: decelerate"),
       ("gap_m < safe_gap", "follow mode"),
       ("veh_speed_kph > set_speed_kph + 5", "overspeed: coast"),
       ("veh_speed_kph < set_speed_kph - 5", "accelerate to set speed")],
      dict(set_speed_kph=100, veh_speed_kph=100, gap_m=80, lead_rel_kph=0, cut_in=0, driver_override=0),
      [("Driver presses accelerator", dict(driver_override=1)),
       ("Traffic jam stop", dict(veh_speed_kph=20, gap_m=3)),
       ("Cut-in at 20 m", dict(cut_in=1, gap_m=20)),
       ("Approach slower lead", dict(gap_m=40, lead_rel_kph=-20)),
       ("Steady following", dict(gap_m=40)),
       ("Downhill overspeed", dict(veh_speed_kph=110)),
       ("Resume after lane change", dict(veh_speed_kph=80)),
       ("Nominal cruise 100 km/h", {}),
       ("Slow traffic, open gap", dict(veh_speed_kph=20)),
       ("Cut-in at safe distance", dict(cut_in=1, gap_m=40)),
       ("Lead pulling away", dict(gap_m=40, lead_rel_kph=10))],
      pre=["int32_t safe_gap = veh_speed_kph / 2 + 5;"]),

    M("adas_ldw_departure", "A", "ADAS", "Lane departure warning", 5,
      "ISO 17361 lane departure warning",
      ["lat_offset_cm", "lat_vel_cms", "turn_signal", "veh_speed_kph"],
      [("veh_speed_kph < 60", "inactive below 60 km/h"),
       ("turn_signal != 0", "intentional lane change"),
       ("lat_offset_cm > 40 && lat_vel_cms > 30", "right departure, fast"),
       ("lat_offset_cm < -40 && lat_vel_cms < -30", "left departure, fast"),
       ("lat_offset_cm > 60 || lat_offset_cm < -60", "on the marking: warn"),
       ("lat_vel_cms > 80 || lat_vel_cms < -80", "rapid drift")],
      dict(lat_offset_cm=0, lat_vel_cms=0, turn_signal=0, veh_speed_kph=90),
      [("Urban drive 50 km/h", dict(veh_speed_kph=50)),
       ("Signalled lane change", dict(turn_signal=1)),
       ("Right drift 0.4 m/s", dict(lat_offset_cm=50, lat_vel_cms=40)),
       ("Left drift 0.4 m/s", dict(lat_offset_cm=-50, lat_vel_cms=-40)),
       ("Riding the line", dict(lat_offset_cm=70)),
       ("Gust-induced drift", dict(lat_vel_cms=90)),
       ("Nominal lane centre", {}),
       ("Right offset, slow drift", dict(lat_offset_cm=50)),
       ("Left line ride", dict(lat_offset_cm=-70)),
       ("Left rapid drift", dict(lat_vel_cms=-90))]),

    M("adas_lka_lane_keep", "B", "ADAS", "Lane keeping assist", 8,
      "UN R79 / Euro NCAP LSS emergency lane keeping",
      ["lat_offset_cm", "lat_vel_cms", "turn_signal", "veh_speed_kph", "hands_on", "road_edge"],
      [("ldw == 0", "below operating speed"),
       ("ldw == 1", "turn signal: suppress"),
       ("hands_on == 0 && (ldw == 2 || ldw == 3)", "hands-off departure: warn + limited steer"),
       ("road_edge != 0 && ldw >= 2 && ldw <= 4", "emergency lane keeping at road edge"),
       ("ldw == 2", "corrective steer left"),
       ("ldw == 3", "corrective steer right"),
       ("ldw == 4 || ldw == 5", "centring assist")],
      dict(lat_offset_cm=0, lat_vel_cms=0, turn_signal=0, veh_speed_kph=90, hands_on=1, road_edge=0),
      [("Urban 50 km/h", dict(veh_speed_kph=50)),
       ("Signalled lane change", dict(turn_signal=1)),
       ("Hands-off right drift", dict(hands_on=0, lat_offset_cm=50, lat_vel_cms=40)),
       ("ELK road-edge, right drift", dict(road_edge=1, lat_offset_cm=50, lat_vel_cms=40)),
       ("LSS right drift", dict(lat_offset_cm=50, lat_vel_cms=40)),
       ("LSS left drift", dict(lat_offset_cm=-50, lat_vel_cms=-40)),
       ("Riding the line", dict(lat_offset_cm=70)),
       ("Nominal lane centre", {}),
       ("Hands-off left drift", dict(hands_on=0, lat_offset_cm=-50, lat_vel_cms=-40)),
       ("Hands-off line ride", dict(hands_on=0, lat_offset_cm=70)),
       ("Road edge, centred", dict(road_edge=1)),
       ("Gust drift", dict(lat_vel_cms=90))],
      pre=["int32_t ldw = adas_ldw_departure(lat_offset_cm, lat_vel_cms, turn_signal, veh_speed_kph);"],
      calls=["adas_ldw_departure"]),

    M("adas_bsd_blind_spot", "A", "ADAS", "Blind-spot detection", 6,
      "ISO 17387 lane change decision aid",
      ["obj_in_zone", "obj_rel_kph", "turn_signal", "veh_speed_kph", "obj_dist_m"],
      [("veh_speed_kph < 12", "inactive"),
       ("obj_in_zone == 0 && obj_rel_kph < 10", "zone clear"),
       ("obj_in_zone != 0 && turn_signal != 0", "level-2 flashing warning"),
       ("obj_in_zone != 0", "level-1 steady indication"),
       ("obj_rel_kph > 30 && obj_dist_m < 40", "fast closing vehicle"),
       ("obj_rel_kph > 10 && turn_signal != 0", "approaching vehicle + signal")],
      dict(obj_in_zone=0, obj_rel_kph=15, turn_signal=0, veh_speed_kph=80, obj_dist_m=60),
      [("Car park manoeuvre", dict(veh_speed_kph=5)),
       ("Empty motorway", dict(obj_rel_kph=0)),
       ("Target in zone, signal on", dict(obj_in_zone=1, turn_signal=1)),
       ("Target in zone", dict(obj_in_zone=1)),
       ("Fast overtaker at 30 m", dict(obj_rel_kph=40, obj_dist_m=30)),
       ("Approaching vehicle, signal on", dict(turn_signal=1)),
       ("Nominal distant traffic", {}),
       ("Fast overtaker far", dict(obj_rel_kph=40)),
       ("Signal with clear zone", dict(turn_signal=1, obj_rel_kph=0))]),

    M("adas_tsr_sign", "QM", "ADAS", "Traffic sign recognition", 4,
      "Urban and motorway sign drive",
      ["sign_kph", "conf_pct", "nav_limit_kph", "veh_speed_kph", "sign_type"],
      [("conf_pct < 40", "low confidence: ignore"),
       ("sign_type == 3", "end of restriction: revert to map"),
       ("sign_type == 2 && conf_pct > 70", "no-overtaking icon"),
       ("nav_limit_kph > 0 && sign_kph != nav_limit_kph && conf_pct < 70", "camera/map conflict: prefer map"),
       ("veh_speed_kph > sign_kph + 10", "overspeed warning"),
       ("veh_speed_kph > sign_kph", "slight overspeed info")],
      dict(sign_kph=100, conf_pct=90, nav_limit_kph=100, veh_speed_kph=90, sign_type=1),
      [("Dirty sign, low confidence", dict(conf_pct=30)),
       ("End-of-limit sign", dict(sign_type=3)),
       ("No-overtaking sign", dict(sign_type=2)),
       ("Map 80 vs camera 100", dict(conf_pct=60, nav_limit_kph=80)),
       ("Overspeed 120 in 100 zone", dict(veh_speed_kph=120)),
       ("Slight overspeed 105", dict(veh_speed_kph=105)),
       ("Nominal motorway", {}),
       ("No-overtaking, low confidence", dict(sign_type=2, conf_pct=60)),
       ("Map/camera agree, medium conf", dict(conf_pct=60))]),

    M("adas_park_assist", "A", "ADAS", "Automated parking assist", 7,
      "ISO 16787 parallel parking, 6 m slot",
      ["slot_len_cm", "veh_speed_kph", "obstacle_cm", "gear_rev", "driver_steer"],
      [("driver_steer != 0", "driver intervention: abort"),
       ("veh_speed_kph > 10", "too fast: suspend"),
       ("obstacle_cm < 30", "emergency stop"),
       ("slot_len_cm < veh_len + 80", "slot too short"),
       ("obstacle_cm < 60 && gear_rev != 0", "creep in reverse"),
       ("gear_rev == 0 && slot_len_cm > veh_len + 200", "forward entry possible"),
       ("gear_rev != 0", "reverse manoeuvre")],
      dict(slot_len_cm=600, veh_speed_kph=5, obstacle_cm=200, gear_rev=0, driver_steer=0),
      [("Driver grabs wheel", dict(driver_steer=1)),
       ("Scanning at 15 km/h", dict(veh_speed_kph=15)),
       ("Pedestrian dummy at 20 cm", dict(obstacle_cm=20)),
       ("5 m slot", dict(slot_len_cm=500)),
       ("Reverse near kerb", dict(obstacle_cm=50, gear_rev=1)),
       ("7 m slot, forward", dict(slot_len_cm=700)),
       ("Reverse entry", dict(gear_rev=1)),
       ("Nominal slot scan", {}),
       ("Forward near obstacle", dict(obstacle_cm=50)),
       ("7 m slot, reverse", dict(slot_len_cm=700, gear_rev=1))],
      pre=["int32_t veh_len = 460;"]),

    M("pwt_throttle_monitor", "C", "Powertrain", "E-Gas level-2 throttle monitor", 5,
      "Unintended-acceleration test drive",
      ["pedal_pct", "throttle_pct", "pedal2_pct", "brake_on", "veh_speed_kph"],
      [("pedal_diff > 10", "redundant pedal mismatch: limp home"),
       ("brake_on != 0 && pedal_pct > 20 && veh_speed_kph > 10", "brake override: idle"),
       ("throttle_pct > pedal_pct + 25", "unintended acceleration: fuel cut"),
       ("throttle_pct > pedal_pct + 10 && veh_speed_kph > 100", "high-speed deviation: limit"),
       ("throttle_pct < pedal_pct - 30", "loss of power: diagnose"),
       ("pedal_pct == 0 && throttle_pct > 5", "idle mismatch")],
      dict(pedal_pct=30, throttle_pct=30, pedal2_pct=30, brake_on=0, veh_speed_kph=60),
      [("Pedal sensor 2 drift", dict(pedal2_pct=50)),
       ("Two-foot driving", dict(brake_on=1)),
       ("Stuck throttle valve", dict(throttle_pct=60)),
       ("Motorway throttle deviation", dict(throttle_pct=45, veh_speed_kph=120)),
       ("Power loss on overtake", dict(pedal_pct=50, pedal2_pct=50, throttle_pct=10)),
       ("Idle creep mismatch", dict(pedal_pct=0, pedal2_pct=0, throttle_pct=8)),
       ("Nominal 60 km/h", {}),
       ("Brake at walking pace", dict(brake_on=1, veh_speed_kph=5)),
       ("Brake with light pedal", dict(brake_on=1, pedal_pct=15, pedal2_pct=15)),
       ("Urban throttle deviation", dict(throttle_pct=45))],
      pre=["int32_t pedal_diff = pedal_pct - pedal2_pct;",
           "if (pedal_diff < 0) { pedal_diff = -pedal_diff; }"]),

    M("pwt_motor_torque_arb", "D", "Powertrain", "EV motor torque arbitration", 6,
      "Launch, tip-in and ESC intervention drive",
      ["driver_req_nm", "esc_req_nm", "veh_speed_kph", "drive_slip_pct", "inv_temp_c", "gear_dir"],
      [("gear_dir == 0 && driver_req_nm > 0", "neutral: zero torque"),
       ("inv_temp_c > 120", "inverter overtemperature: derate"),
       ("esc_req_nm >= 0 && esc_req_nm < driver_req_nm", "ESC torque limit wins"),
       ("tcs == 2", "launch spin: cut torque"),
       ("tcs == 4 || tcs == 5", "slip torque reduction"),
       ("gear_dir == 2 && veh_speed_kph > 5", "reverse at speed: inhibit"),
       ("driver_req_nm > 400 && veh_speed_kph < 10", "launch torque limit")],
      dict(driver_req_nm=200, esc_req_nm=-1, veh_speed_kph=50, drive_slip_pct=3, inv_temp_c=60, gear_dir=1),
      [("Tip-in in neutral", dict(gear_dir=0)),
       ("Trailer tow, hot inverter", dict(inv_temp_c=130)),
       ("ESC intervention mid-corner", dict(esc_req_nm=100)),
       ("Launch on ice", dict(drive_slip_pct=40, veh_speed_kph=10)),
       ("Wet-road tip-in", dict(drive_slip_pct=20)),
       ("Reverse at 10 km/h", dict(gear_dir=2, veh_speed_kph=10)),
       ("Full launch from standstill", dict(driver_req_nm=500, veh_speed_kph=5)),
       ("Nominal cruise", {}),
       ("ESC request above driver", dict(esc_req_nm=300)),
       ("Motorway slip", dict(veh_speed_kph=130, drive_slip_pct=8)),
       ("Full request at speed", dict(driver_req_nm=500))],
      pre=["int32_t tcs = stb_tcs_traction(drive_slip_pct, veh_speed_kph, 40, 0, 0);"],
      calls=["stb_tcs_traction"]),

    M("pwt_gear_select", "B", "Powertrain", "Shift-by-wire and park lock", 4,
      "Park-lock engagement on 10% grade",
      ["req_gear", "veh_speed_kph", "brake_on", "door_open", "grade_pct"],
      [("req_gear == 0 && veh_speed_kph > 3", "park request at speed: reject"),
       ("door_open != 0 && veh_speed_kph < 2 && req_gear != 0", "auto park: driver leaving"),
       ("req_gear == 1 && veh_speed_kph > 5", "reverse at speed: reject"),
       ("brake_on == 0 && req_gear != 2 && veh_speed_kph < 1", "brake required to shift"),
       ("req_gear == 0 && grade_pct > 8", "park on steep grade: EPB assist"),
       ("req_gear == 0", "engage park"),
       ("req_gear == 1", "engage reverse")],
      dict(req_gear=3, veh_speed_kph=20, brake_on=0, door_open=0, grade_pct=0),
      [("P pressed at 20 km/h", dict(req_gear=0)),
       ("Door opened in D", dict(door_open=1, veh_speed_kph=0)),
       ("R pressed at 20 km/h", dict(req_gear=1)),
       ("Shift at standstill without brake", dict(veh_speed_kph=0)),
       ("Park on 10% grade", dict(req_gear=0, veh_speed_kph=0, brake_on=1, grade_pct=10)),
       ("Park on flat", dict(req_gear=0, veh_speed_kph=0, brake_on=1)),
       ("Reverse at standstill", dict(req_gear=1, veh_speed_kph=0, brake_on=1)),
       ("Nominal drive in D", {}),
       ("Door opened while rolling", dict(door_open=1, veh_speed_kph=5)),
       ("Neutral at standstill", dict(req_gear=2, veh_speed_kph=0))]),

    M("pwt_regen_blend", "C", "Powertrain", "Regenerative / friction brake blending", 6,
      "100-0 km/h blended braking",
      ["brake_req_bar", "veh_speed_kph", "soc_pct", "wheel_speed_kph", "batt_temp_c"],
      [("abs_state == 4", "ABS active: friction only"),
       ("soc_pct > 95", "battery full: friction"),
       ("batt_temp_c < 0 || batt_temp_c > 50", "battery temperature limit: friction"),
       ("abs_state == 1", "low speed: friction hold"),
       ("abs_state == 2", "coast regeneration"),
       ("brake_req_bar > 60", "heavy demand: blended"),
       ("soc_pct > 85", "reduced regeneration")],
      dict(brake_req_bar=30, veh_speed_kph=80, soc_pct=50, wheel_speed_kph=76, batt_temp_c=25),
      [("Wet stop, ABS cycling", dict(wheel_speed_kph=60)),
       ("Downhill with full battery", dict(soc_pct=98)),
       ("Winter morning -5 C", dict(batt_temp_c=-5)),
       ("Final metres to stop", dict(veh_speed_kph=5, wheel_speed_kph=5)),
       ("Lift-off coasting", dict(brake_req_bar=2)),
       ("Hard stop 70 bar", dict(brake_req_bar=70)),
       ("Stop at 90% SOC", dict(soc_pct=90)),
       ("Nominal 80 km/h stop", {}),
       ("Desert heat 55 C", dict(batt_temp_c=55)),
       ("Hard stop at high SOC", dict(brake_req_bar=70, soc_pct=90))],
      pre=["int32_t abs_state = brk_abs_slip_ctrl(veh_speed_kph, wheel_speed_kph, brake_req_bar, 60, 1);"],
      calls=["brk_abs_slip_ctrl"]),

    M("bms_cell_protect", "D", "Battery", "HV battery cell protection", 15,
      "DC fast charge and hot-climate drive",
      ["cell_max_mv", "cell_min_mv", "cell_temp_c", "current_a", "charging", "isolation_kohm"],
      [("isolation_kohm < 100", "isolation fault: open contactors"),
       ("cell_max_mv > 4250 || cell_temp_c > 65", "overvoltage / overtemperature: open"),
       ("cell_min_mv < 2800 && charging == 0", "undervoltage: open"),
       ("charging != 0 && cell_max_mv > 4150", "end-of-charge taper"),
       ("cell_temp_c > 50 && current_a > 200", "hot at high current: derate"),
       ("cell_temp_c < 0 && charging != 0", "cold charging: limit"),
       ("cell_max_mv - cell_min_mv > 150", "imbalance: balance"),
       ("current_a > 400", "overcurrent warning")],
      dict(cell_max_mv=3900, cell_min_mv=3850, cell_temp_c=30, current_a=100, charging=0, isolation_kohm=500),
      [("Isolation fault after wading", dict(isolation_kohm=50)),
       ("Overcharge 4.30 V", dict(cell_max_mv=4300)),
       ("Deep discharge 2.70 V", dict(cell_min_mv=2700)),
       ("DC fast charge, 4.20 V", dict(charging=1, cell_max_mv=4200)),
       ("Hot track lap, 250 A", dict(cell_temp_c=55, current_a=250)),
       ("Cold DC charge -5 C", dict(cell_temp_c=-5, charging=1)),
       ("Aged pack imbalance", dict(cell_min_mv=3700)),
       ("Full-power launch 450 A", dict(current_a=450)),
       ("Nominal highway drive", {}),
       ("Cell overtemperature 70 C", dict(cell_temp_c=70)),
       ("Low cell while charging", dict(cell_min_mv=2700, cell_max_mv=2800, charging=1)),
       ("Hot cruise, low current", dict(cell_temp_c=55))]),

    M("pas_airbag_deploy", "D", "Passive safety", "Frontal / side airbag deployment", 12,
      "Rough-road misuse no-fire (Belgian pave, curb strike) and sled pulses",
      ["decel_g10", "delta_v_kph", "seat_occupied", "belt_buckled", "crash_type"],
      [("decel_g10 < 50", "below wake-up threshold: no fire"),
       ("crash_type == 4", "misuse event (pothole, curb): no fire"),
       ("delta_v_kph > 40 && seat_occupied != 0 && belt_buckled == 0", "unbelted high severity: stage 2"),
       ("delta_v_kph > 25 && seat_occupied != 0", "stage 1"),
       ("crash_type == 2 && decel_g10 > 150", "side impact: curtain"),
       ("crash_type == 3 && decel_g10 > 100", "rollover: curtain + pretensioner"),
       ("delta_v_kph > 15", "pretensioner only")],
      dict(decel_g10=60, delta_v_kph=10, seat_occupied=1, belt_buckled=1, crash_type=1),
      [("Belgian pave rough road", dict(decel_g10=20)),
       ("Curb strike 20 km/h", dict(crash_type=4)),
       ("Unbelted 56 km/h sled", dict(delta_v_kph=50, belt_buckled=0)),
       ("Belted 32 km/h sled", dict(delta_v_kph=30)),
       ("Side pole pulse", dict(crash_type=2, decel_g10=200)),
       ("Rollover pulse", dict(crash_type=3, decel_g10=150)),
       ("Low-speed barrier 20 km/h", dict(delta_v_kph=20)),
       ("Nominal pothole-free bump", {}),
       ("Unbelted, empty seat", dict(delta_v_kph=50, belt_buckled=0, seat_occupied=0)),
       ("High dv, empty seat", dict(delta_v_kph=30, seat_occupied=0)),
       ("Side impact, low pulse", dict(crash_type=2, decel_g10=100))]),

    M("bms_contactor_ctrl", "C", "Battery", "HV contactor control", 3,
      "Crash HV disconnect and precharge test",
      ["hv_req", "decel_g10", "delta_v_kph", "precharge_pct", "iso_fault"],
      [("bag == 3 || bag == 2", "crash: open contactors"),
       ("iso_fault != 0", "isolation fault: open"),
       ("hv_req == 0", "HV off request"),
       ("bag == 6", "minor crash: delayed open"),
       ("precharge_pct < 95", "precharge in progress"),
       ("hv_req == 2 && precharge_pct >= 95", "fast-charge close")],
      dict(hv_req=1, decel_g10=20, delta_v_kph=0, precharge_pct=100, iso_fault=0),
      [("Crash pulse 30 km/h", dict(decel_g10=60, delta_v_kph=30)),
       ("Isolation monitor trip", dict(iso_fault=1)),
       ("Key off", dict(hv_req=0)),
       ("Minor crash 20 km/h", dict(decel_g10=60, delta_v_kph=20)),
       ("Precharge at key on", dict(precharge_pct=50)),
       ("DC charger connected", dict(hv_req=2)),
       ("Nominal drive", {}),
       ("Key off during precharge", dict(hv_req=0, precharge_pct=50)),
       ("Charge request during precharge", dict(hv_req=2, precharge_pct=50))],
      pre=["int32_t bag = pas_airbag_deploy(decel_g10, delta_v_kph, 1, 1, 1);"],
      calls=["pas_airbag_deploy"]),

    M("pas_belt_pretension", "C", "Passive safety", "Seat-belt pretensioner", 4,
      "Pre-crash: AEB stop and evasive lane change",
      ["decel_g10", "delta_v_kph", "belt_buckled", "aeb_active", "lat_acc_mg"],
      [("belt_buckled == 0", "not buckled"),
       ("bag == 3 || bag == 6", "crash: pyrotechnic pretension"),
       ("aeb_active != 0 && decel_g10 > 30", "pre-crash reversible pretension"),
       ("lat_acc_mg > 700", "evasive manoeuvre: reversible pretension"),
       ("aeb_active != 0", "AEB warning: haptic belt"),
       ("decel_g10 > 40", "hard braking: slack removal")],
      dict(decel_g10=10, delta_v_kph=0, belt_buckled=1, aeb_active=0, lat_acc_mg=100),
      [("Unbuckled drive", dict(belt_buckled=0)),
       ("Crash pulse 30 km/h", dict(decel_g10=60, delta_v_kph=30)),
       ("AEB full stop", dict(aeb_active=1, decel_g10=40)),
       ("Evasive double lane change", dict(lat_acc_mg=800)),
       ("AEB warning phase", dict(aeb_active=1)),
       ("Driver panic braking", dict(decel_g10=45)),
       ("Nominal drive", {}),
       ("Minor crash 20 km/h", dict(decel_g10=60, delta_v_kph=20)),
       ("AEB light braking", dict(aeb_active=1, decel_g10=20))],
      pre=["int32_t bag = pas_airbag_deploy(decel_g10, delta_v_kph, 1, belt_buckled, 1);"],
      calls=["pas_airbag_deploy"]),

    M("pas_occupant_class", "B", "Passive safety", "Occupant classification", 3,
      "Passenger seat: adult, child seat, empty",
      ["seat_weight_kg", "child_seat_tag", "seat_pos_mm", "belt_tension_n", "sensor_ok"],
      [("sensor_ok == 0", "sensor fault: airbag on + lamp"),
       ("child_seat_tag != 0", "tagged child seat: suppress airbag"),
       ("seat_weight_kg < 15", "empty seat"),
       ("seat_weight_kg < 35 && belt_tension_n > 100", "cinched child seat: suppress"),
       ("seat_weight_kg < 50", "small occupant: low power"),
       ("seat_pos_mm < 100", "seat full forward: depowered")],
      dict(seat_weight_kg=75, child_seat_tag=0, seat_pos_mm=300, belt_tension_n=20, sensor_ok=1),
      [("Mat sensor fault", dict(sensor_ok=0)),
       ("Tagged rear-facing child seat", dict(child_seat_tag=1)),
       ("Empty passenger seat", dict(seat_weight_kg=10)),
       ("Cinched booster seat", dict(seat_weight_kg=25, belt_tension_n=150)),
       ("5th-percentile female", dict(seat_weight_kg=40)),
       ("Adult seat full forward", dict(seat_pos_mm=50)),
       ("Nominal 50th-percentile male", {}),
       ("Light occupant, loose belt", dict(seat_weight_kg=25))]),

    M("bdy_headlamp_ctrl", "B", "Body", "Headlamp and auto high beam control", 10,
      "Night drive: oncoming traffic and tunnel entry",
      ["ambient_lux", "oncoming", "veh_speed_kph", "lamp_fault", "switch_pos"],
      [("lamp_fault != 0", "lamp fault: fail-safe low beam"),
       ("switch_pos == 0 && ambient_lux > 1000", "off in daylight"),
       ("switch_pos == 1", "manual low beam"),
       ("ambient_lux < 50 && oncoming == 0 && veh_speed_kph > 40", "auto high beam"),
       ("ambient_lux < 50", "auto low beam"),
       ("ambient_lux < 1000 && veh_speed_kph > 0", "tunnel / dusk: low beam")],
      dict(ambient_lux=5000, oncoming=0, veh_speed_kph=50, lamp_fault=0, switch_pos=2),
      [("LED driver fault at night", dict(lamp_fault=1)),
       ("Daylight with switch off", dict(switch_pos=0)),
       ("Manual low beam", dict(switch_pos=1)),
       ("Unlit rural road", dict(ambient_lux=10)),
       ("Oncoming traffic at night", dict(ambient_lux=10, oncoming=1)),
       ("Tunnel entry", dict(ambient_lux=500)),
       ("Nominal daylight auto", {}),
       ("Dark, slow village drive", dict(ambient_lux=10, veh_speed_kph=30)),
       ("Switch off at night", dict(switch_pos=0, ambient_lux=10))]),

    M("bdy_wiper_rain", "QM", "Body", "Rain-sensing wiper control", 5,
      "Rain tunnel and spray drive",
      ["rain_level", "veh_speed_kph", "switch_pos", "washer_req", "wiper_stall"],
      [("wiper_stall != 0", "motor stall: stop"),
       ("washer_req != 0", "wash cycle"),
       ("switch_pos == 3", "manual fast"),
       ("switch_pos == 2 && rain_level > 6", "auto high"),
       ("switch_pos == 2 && rain_level > 2", "auto low"),
       ("switch_pos == 2 && rain_level > 0 && veh_speed_kph > 0", "intermittent")],
      dict(rain_level=0, veh_speed_kph=50, switch_pos=2, washer_req=0, wiper_stall=0),
      [("Ice-bound blades", dict(wiper_stall=1)),
       ("Washer request", dict(washer_req=1)),
       ("Manual fast", dict(switch_pos=3)),
       ("Rain tunnel heavy", dict(rain_level=8)),
       ("Rain tunnel moderate", dict(rain_level=4)),
       ("Light spray from lorry", dict(rain_level=1)),
       ("Nominal dry auto", {}),
       ("Heavy rain, switch off", dict(rain_level=8, switch_pos=0)),
       ("Light rain at standstill", dict(rain_level=1, veh_speed_kph=0))]),

    M("chs_tpms_monitor", "A", "Chassis", "Tyre pressure monitoring", 10,
      "UN R141 / FMVSS 138 slow-leak drive",
      ["press_kpa", "nominal_kpa", "temp_c", "sensor_batt_pct", "veh_speed_kph"],
      [("sensor_batt_pct < 5", "sensor lost: malfunction lamp"),
       ("veh_speed_kph < 25", "below detection speed"),
       ("drop_pct > 25", "hazardous under-inflation"),
       ("drop_pct > 20 && temp_c > 60", "hot and low"),
       ("press_kpa > nominal_kpa + 60", "over-inflated"),
       ("drop_pct > 10", "advisory")],
      dict(press_kpa=240, nominal_kpa=240, temp_c=30, sensor_batt_pct=80, veh_speed_kph=80),
      [("Dead sensor battery", dict(sensor_batt_pct=2)),
       ("Urban crawl", dict(veh_speed_kph=10)),
       ("Valve leak, 170 kPa", dict(press_kpa=170)),
       ("Hot motorway, 185 kPa", dict(press_kpa=185, temp_c=70)),
       ("Over-inflated 310 kPa", dict(press_kpa=310)),
       ("Slow leak 210 kPa", dict(press_kpa=210)),
       ("Nominal motorway", {}),
       ("Low and cool", dict(press_kpa=185)),
       ("Hot, nominal pressure", dict(temp_c=70))],
      pre=["int32_t drop_pct = ((nominal_kpa - press_kpa) * 100) / (nominal_kpa + 1);"]),

    M("gw_dtc_manager", "QM", "Gateway", "Diagnostic trouble code manager", 3,
      "Diagnostic session during test drive",
      ["fault_code", "fault_count", "ign_cycles_ok", "freeze_frame", "veh_speed_kph"],
      [("fault_code == 0", "no fault"),
       ("fault_count > 5 && freeze_frame != 0", "confirmed with snapshot"),
       ("fault_count > 5", "confirmed"),
       ("ign_cycles_ok > 40", "aged out: healed"),
       ("fault_count > 1 && veh_speed_kph > 0", "pending while driving"),
       ("fault_code > 32768", "network DTC")],
      dict(fault_code=257, fault_count=1, ign_cycles_ok=0, freeze_frame=0, veh_speed_kph=50),
      [("Clean drive cycle", dict(fault_code=0)),
       ("Repeated fault with freeze frame", dict(fault_count=6, freeze_frame=1)),
       ("Repeated fault", dict(fault_count=6)),
       ("Healed after 50 cycles", dict(ign_cycles_ok=50)),
       ("Pending fault while driving", dict(fault_count=3)),
       ("CAN timeout DTC", dict(fault_code=40000)),
       ("Nominal single occurrence", {}),
       ("Pending at standstill", dict(fault_count=3, veh_speed_kph=0)),
       ("Snapshot without confirmation", dict(freeze_frame=1))]),
]


def macro(name: str) -> str:
    return "MUT_" + name.upper()


def header(m) -> str:
    g = m["name"].upper() + "_H"
    args = ", ".join(f"int32_t {p}" for p in m["params"])
    return (f"#ifndef {g}\n#define {g}\n\n#include <stdint.h>\n\n"
            f"/* {m['function']} (ISO 26262 ASIL {m['asil']}) */\n"
            f"int32_t {m['name']}({args});\n\n#endif /* {g} */\n")


def source(m) -> str:
    mac = macro(m["name"])
    units = m["minutes"] * UNITS_PER_MIN
    args = ",\n".join(" " * (9 + len(m["name"])) + f"int32_t {p}" for p in m["params"]).lstrip()
    out = [
        "/**",
        f" * @file {m['name']}.c",
        f" * @brief {m['function']}",
        " *",
        f" * ISO 26262 rating: ASIL {m['asil']}. Subsystem: {m['subsystem']}.",
        f" * Test drives: {m['standard']} ({m['minutes']} min per run).",
        " *",
        f" * Seeded fault: building with -D{mac}=k negates decision k.",
        " * Generated by automotive/tools/generate_automotive.py; edit the spec there.",
        " */",
        "",
        '#include "auto_types.h"',
    ]
    out += [f'#include "{c}.h"' for c in m["calls"]]
    out += ["", f"#ifndef {mac}", f"#define {mac} (-1)", "#endif",
            f"#define D(k, c) MUT_DECISION({mac}, (k), (c))", "",
            f"int32_t {m['name']}({args})", "{",
            f"    /* Representative processing load: {m['minutes']} min test-drive maneuver */",
            f"    auto_workload({units});", ""]
    out += [f"    {p}" for p in m["pre"]]
    out += ["    int32_t action;", ""]
    for k, (cond, comment) in enumerate(m["decisions"]):
        kw = "if" if k == 0 else "else if"
        out += [f"    {kw} (D({k}, {cond}))", "    {",
                f"        action = {k};  /* {comment} */", "    }"]
    out += ["    else", "    {",
            f"        action = {len(m['decisions'])};  /* nominal: no intervention */", "    }",
            "", "    return action;", "}", ""]
    return "\n".join(out)


def vector_values(m, overrides):
    v = dict(m["nominal"])
    v.update(overrides)
    assert set(v) == set(m["params"]), (m["name"], set(v) ^ set(m["params"]))
    return [v[p] for p in m["params"]]


def compute_expected(spec) -> dict:
    """Run every vector against the clean build (gcc) and return outputs per module."""
    lines = ['#include <stdio.h>', '#include "auto_types.h"']
    lines += [f'#include "{m["name"]}.h"' for m in spec]
    lines += ["int main(void)", "{"]
    for m in spec:
        for _, ov in m["vectors"]:
            args = ", ".join(str(x) for x in vector_values(m, ov))
            lines.append(f'    printf("{m["name"]} %ld\\n", (long){m["name"]}({args}));')
    lines += ["    return 0;", "}"]
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "probe.c"
        exe = Path(td) / "probe.exe"
        probe.write_text("\n".join(lines), encoding="utf-8")
        srcs = [str(AUTO / "src" / f"{m['name']}.c") for m in spec]
        subprocess.run(["gcc", "-O0", "-I", str(AUTO / "include"), "-o", str(exe), str(probe)] + srcs,
                       check=True)
        out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
    res: dict = {}
    for line in out.splitlines():
        name, val = line.split()
        res.setdefault(name, []).append(int(val))
    return res


def test_driver(m, expected) -> str:
    n = len(m["params"])
    fields = "".join(f"    int32_t {p};\n" for p in m["params"])
    proto_args = ", ".join(f"int32_t {p}" for p in m["params"])
    rows = []
    for (label, ov), exp in zip(m["vectors"], expected):
        vals = ", ".join(f"{x:5d}" for x in vector_values(m, ov))
        rows.append(f"    {{ {vals}, {exp:2d} }},  /* {label} */")
    call = ", ".join(f"tc.{p}" for p in m["params"])
    return f"""/* Test driver for {m['name']} (ISO 26262 ASIL {m['asil']})
 * Each vector is one test-drive run: {m['standard']}.
 * Expected values come from the clean implementation (golden reference).
 * Generated by automotive/tools/generate_automotive.py. */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t {m['name']}({proto_args});

typedef struct
{{
{fields}    int32_t expected;
}} test_case_t;

static const test_case_t TEST_CASES[] =
{{
{chr(10).join(rows)}
}};

int main(int argc, char * argv[])
{{
    if (argc < 2)
    {{
        (void)fprintf(stderr, "usage: test_{m['name']} <index>\\n");
        return 2;
    }}

    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));

    if ((index < 0) || (index >= count))
    {{
        (void)fprintf(stderr, "invalid index\\n");
        return 2;
    }}

    const test_case_t tc = TEST_CASES[index];
    const int32_t result = {m['name']}({call});

    if (result != tc.expected)
    {{
        (void)printf("FAIL {m['name']} idx=%ld exp=%ld got=%ld\\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }}

    (void)printf("OK {m['name']} idx=%ld\\n", (long)index);
    return 0;
}}
"""


def cmake(spec) -> str:
    out = ["cmake_minimum_required(VERSION 3.13)",
           "project(mcdc_automotive_experiment C)", "",
           "set(CMAKE_C_STANDARD 11)", "",
           "# Seeded faults: -DMUTANTS=\"MUT_ADAS_AEB_DECISION=3;MUT_STR_EPS_ASSIST=0\"",
           "# negates decision k of each listed module. Empty MUTANTS = clean build.",
           'set(MUTANTS "" CACHE STRING "Semicolon-separated mutant definitions")',
           "if(MUTANTS)", "    add_compile_definitions(${MUTANTS})", "endif()", "",
           "include_directories(${PROJECT_SOURCE_DIR}/include)", "",
           'if (CMAKE_C_COMPILER_ID STREQUAL "GNU")',
           "    add_compile_options(-O0 -g --coverage -fprofile-arcs -ftest-coverage)",
           "    link_libraries(gcov)", "endif()", ""]
    for m in spec:
        out.append(f"add_library({m['name']} STATIC src/{m['name']}.c)")
    out.append("")
    for m in spec:
        for c in m["calls"]:
            out.append(f"target_link_libraries({m['name']} PUBLIC {c})")
    out.append("")
    for m in spec:
        out.append(f"add_executable(test_{m['name']} tests/test_{m['name']}.c)")
        out.append(f"target_link_libraries(test_{m['name']} {m['name']})")
    return "\n".join(out) + "\n"


def main() -> None:
    names = [m["name"] for m in SPEC]
    assert len(names) == 30 and len(set(names)) == 30
    for d in ("include", "src", "tests", "data"):
        (AUTO / d).mkdir(parents=True, exist_ok=True)
    for m in SPEC:
        assert len(m["decisions"]) >= 6, m["name"]
        (AUTO / "include" / f"{m['name']}.h").write_text(header(m), encoding="utf-8")
        (AUTO / "src" / f"{m['name']}.c").write_text(source(m), encoding="utf-8")

    expected = compute_expected(SPEC)
    bad = []
    for m in SPEC:
        exp = expected[m["name"]]
        k = len(m["decisions"])
        got = exp[:k]
        if got != list(range(k)):
            bad.append(f"{m['name']}: trigger outputs {got}, want {list(range(k))}")
        (AUTO / "tests" / f"test_{m['name']}.c").write_text(test_driver(m, exp), encoding="utf-8")
    if bad:
        raise SystemExit("Vector layout broken:\n  " + "\n  ".join(bad))

    (AUTO / "CMakeLists.txt").write_text(cmake(SPEC), encoding="utf-8")
    with (AUTO / "data" / "module_catalog.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "asil", "subsystem", "function", "maneuver_min",
                    "workload_units", "n_decisions", "n_vectors", "test_drive"])
        for m in SPEC:
            w.writerow([m["name"] + ".c", m["asil"], m["subsystem"], m["function"], m["minutes"],
                        m["minutes"] * UNITS_PER_MIN, len(m["decisions"]), len(m["vectors"]),
                        m["standard"]])
    total = sum(len(m["vectors"]) for m in SPEC)
    print(f"Generated 30 modules, {total} vectors; trigger layout verified.")


if __name__ == "__main__":
    main()
