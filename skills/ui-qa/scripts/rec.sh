#!/usr/bin/env bash
# Records a simulator, emulator or device screen, one scenario at a time.
#
#   QA_PLATFORM=ios|android rec.sh start <name> [device id]
#   QA_PLATFORM=ios|android rec.sh stop
#
# ios:     xcrun simctl recordVideo  -> $QA_DIR/raw/<name>.mov
#          without a device id it records the only booted simulator
# android: adb shell screenrecord    -> $QA_DIR/raw/<name>.mp4
#          without a device id it uses adb's default device; screenrecord
#          stops by itself after 3 minutes on most Android versions
#
# QA_DIR defaults to ./qa. The browser is recorded by its driver, not here.
set -euo pipefail

QA_DIR=${QA_DIR:-./qa}
PLATFORM=${QA_PLATFORM:-}
STATE="$QA_DIR/.rec"
mkdir -p "$QA_DIR/raw"

usage() {
  echo "usage: QA_PLATFORM=ios|android rec.sh start <name> [device id] | rec.sh stop" >&2
  exit 2
}

CMD=${1:-}
case "$CMD" in
  start)
    NAME=${2:-}
    DEVICE=${3:-}
    [[ -n "$NAME" ]] || usage
    [[ -d "$STATE" ]] && { echo "already recording $(cat "$STATE/name"); stop it first" >&2; exit 1; }
    case "$PLATFORM" in
      ios)
        if [[ -z "$DEVICE" ]]; then
          BOOTED=()
          while IFS= read -r line; do
            [[ -n "$line" ]] && BOOTED+=("$line")
          done < <(xcrun simctl list devices booted | grep -Eo '[0-9A-F-]{36}' || true)
          if (( ${#BOOTED[@]} != 1 )); then
            echo "${#BOOTED[@]} simulators booted; pass the UDID" >&2
            exit 1
          fi
          DEVICE=${BOOTED[0]}
        fi
        OUT="$QA_DIR/raw/$NAME.mov"
        rm -f "$OUT" "$QA_DIR/raw/$NAME.log"
        # Restore default SIGINT before exec so non-interactive background jobs honor `kill -INT` on stop.
        nohup python3 -c 'import os, signal, sys; signal.signal(signal.SIGINT, signal.SIG_DFL); os.execvp(sys.argv[1], sys.argv[1:])' \
          xcrun simctl io "$DEVICE" recordVideo --codec=h264 --force "$OUT" > "$QA_DIR/raw/$NAME.log" 2>&1 &
        ;;
      android)
        ADB=(adb)
        [[ -n "$DEVICE" ]] && ADB=(adb -s "$DEVICE")
        "${ADB[@]}" get-state > /dev/null || { echo "no Android device; pass the serial" >&2; exit 1; }
        OUT="$QA_DIR/raw/$NAME.mp4"
        rm -f "$OUT" "$QA_DIR/raw/$NAME.log"
        "${ADB[@]}" shell rm -f "/sdcard/qa-$NAME.mp4"
        nohup "${ADB[@]}" shell screenrecord "/sdcard/qa-$NAME.mp4" > "$QA_DIR/raw/$NAME.log" 2>&1 &
        ;;
      *)
        usage
        ;;
    esac
    REC_PID=$!
    mkdir -p "$STATE"
    echo "$REC_PID" > "$STATE/pid"
    echo "$NAME" > "$STATE/name"
    echo "$PLATFORM" > "$STATE/platform"
    echo "$DEVICE" > "$STATE/device"
    echo "$OUT" > "$STATE/out"
    for ((i = 0; i < 20; i++)); do
      kill -0 "$REC_PID" 2>/dev/null || { cat "$QA_DIR/raw/$NAME.log" >&2; rm -rf "$STATE"; exit 1; }
      case "$PLATFORM" in
        ios)
          if [[ -e "$OUT" ]] || grep -q "Recording started" "$QA_DIR/raw/$NAME.log" 2>/dev/null; then
            break
          fi
          ;;
        android)
          if "${ADB[@]}" shell "[ -e /sdcard/qa-$NAME.mp4 ]" 2>/dev/null; then
            break
          fi
          ;;
      esac
      sleep 0.15
    done
    kill -0 "$REC_PID" 2>/dev/null || { cat "$QA_DIR/raw/$NAME.log" >&2; rm -rf "$STATE"; exit 1; }
    echo "recording $OUT"
    ;;
  stop)
    [[ -d "$STATE" ]] || { echo "not recording" >&2; exit 1; }
    PID=$(cat "$STATE/pid")
    NAME=$(cat "$STATE/name")
    DEVICE=$(cat "$STATE/device")
    OUT=$(cat "$STATE/out")
    case "$(cat "$STATE/platform")" in
      ios)
        kill -INT "$PID" 2>/dev/null || true
        for ((i = 0; i < 100; i++)); do
          kill -0 "$PID" 2>/dev/null || break
          sleep 0.1
        done
        if kill -0 "$PID" 2>/dev/null; then
          kill -TERM "$PID" 2>/dev/null || true
          for ((i = 0; i < 20; i++)); do
            kill -0 "$PID" 2>/dev/null || break
            sleep 0.1
          done
        fi
        ;;
      android)
        ADB=(adb)
        [[ -n "$DEVICE" ]] && ADB=(adb -s "$DEVICE")
        # Stopping screenrecord on the device lets it finish the file; killing adb alone can leave it unplayable.
        "${ADB[@]}" shell pkill -INT screenrecord || true
        while kill -0 "$PID" 2>/dev/null; do sleep 0.1; done
        for ((i = 0; i < 10; i++)); do
          "${ADB[@]}" shell "pidof screenrecord >/dev/null 2>&1" || break
          sleep 0.1
        done
        sleep 0.2
        "${ADB[@]}" pull "/sdcard/qa-$NAME.mp4" "$OUT" > /dev/null
        "${ADB[@]}" shell rm -f "/sdcard/qa-$NAME.mp4"
        ;;
    esac
    rm -rf "$STATE"
    echo "saved $OUT"
    ;;
  *)
    usage
    ;;
esac
