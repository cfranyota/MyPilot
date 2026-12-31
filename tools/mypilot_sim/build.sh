#!/bin/zsh
# Compiles the settings and messaging code the UI needs. Skips what hasn't changed. Run from the top of the project.
set -e
L=tools/mypilot_sim/local; PY=$L/venv/bin/python; CAP=$L/capnp; GEN=$L/build/openpilot/cereal/gen/cpp
MSGQ=msgq_repo/msgq; VISION=$MSGQ/visionipc
SUFFIX=$($PY -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")
PARAMS=openpilot/common/libparams_c.dylib; IPC=$MSGQ/_ipc$SUFFIX; VIPC=$VISION/_visionipc$SUFFIX

# is $1 missing, or older than any of the other files?
stale() {
  local out=$1 f; shift
  [[ -e $out ]] || return 0
  for f in $@; do [[ $f -nt $out ]] && return 0; done
  return 1
}

schemas=(openpilot/cereal/{log,deprecated,custom}.capnp opendbc_repo/opendbc/car/car.capnp)
jobs_=()
if stale $PARAMS $schemas openpilot/common/{params,params_c,util}.cc openpilot/common/{params,params_keys,util,swaglog}.h $0; then
  echo "Preparing settings..."
  (
    mkdir -p $GEN
    PATH=$PWD/$CAP/bin:$PATH capnp compile --src-prefix=openpilot/cereal --src-prefix=opendbc_repo/opendbc/car --import-path=opendbc_repo/opendbc/car \
      -I$CAP/include $schemas -oc++:$GEN
    # stand-in for the logger
    echo 'void cloudlog_e(int, const char*, int, const char*, const char*, ...) {}' > $L/build/log.cc
    clang++ -std=c++20 -O1 -w -shared -I$GEN -I$L/build -I. -Iopenpilot -I$CAP/include $GEN/*.c++ openpilot/common/{params,params_c,util}.cc $L/build/log.cc \
      $CAP/lib/libcapnp.a $CAP/lib/libkj.a -o $PARAMS.new.dylib
    mv $PARAMS.new.dylib $PARAMS
  ) & jobs_+=$!
fi

NB=$($PY -c "import nanobind, pathlib; print(pathlib.Path(nanobind.source_dir()).parent)")
flags=(-std=c++20 -O1 -w -fPIC -fvisibility=hidden -fno-strict-aliasing -bundle -undefined dynamic_lookup -Imsgq_repo -Iopenpilot
       -I$($PY -c "import sysconfig; print(sysconfig.get_paths()['include'])") -I$NB/include -I$NB/ext/robin_map/include)
base=($MSGQ/{ipc,event,msgq}.cc)
if stale $IPC $MSGQ/*.(cc|h) $0; then
  echo "Preparing messaging..."
  (clang++ $flags $base $MSGQ/ipc_py.cc $NB/src/nb_combined.cpp -o $L/ipc.new && mv $L/ipc.new $IPC) & jobs_+=$!
fi
if stale $VIPC $MSGQ/*.(cc|h) $VISION/*.(cc|h) $0; then
  (clang++ $flags $base $VISION/{visionipc,visionipc_server,visionipc_client,visionbuf,visionipc_py}.cc $NB/src/nb_combined.cpp -o $L/vipc.new && mv $L/vipc.new $VIPC) & jobs_+=$!
fi
for j in $jobs_; do wait $j; done
