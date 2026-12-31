# 팀 마이크로덕 Linux 실행 명령

Linux 또는 WSL2에서 프로젝트 루트를 기준으로 아래 명령을 실행한다. 설치에는 Git과 `uv`가 필요하다. GPU 모드에는 CUDA를 지원하는 NVIDIA GPU와 드라이버가 필요하다.

## 설치

```bash
bash command/Linux/setup_training_linux.sh
```

공식 `pollen-robotics/microduck_rl`의 커밋 `5cb94ac`를 `.training/upstream/`에 받고, 그 커밋의 `uv.lock`을 사용해 Python 3.12 가상환경을 `.training/venv/`에 설치한다. 잠금 파일은 BAM을 `7aa9bb8`로 고정한다. 학습 명령은 이 가상환경의 Python을 직접 실행한다. 기존 Mac 명령은 `command/Mac/read.me`에 있다.

## 기본 로봇 열기

```bash
bash command/Linux/view_robot.sh
```

팀 로봇의 기본 씬을 학습 정책 없이 연다. 컨테이너에서 `DISPLAY`가 비어 있으면 Viewer 대신 `.training/default-robot.mp4`를 저장한다.

## CPU로 1회 검증

```bash
bash command/Linux/train_linux.sh cpu-smoke
```

평지 보행 태스크 `Mjlab-Velocity-Flat-MicroDuck`을 환경 4개에서 1회 업데이트한다. 학습기는 `microduck/model/` 아래의 `robot_walk.xml`을 직접 읽고, 성공적으로 로드한 경로를 로그에 남긴다. 기존 정책 체크포인트는 읽지 않는다.

## GPU 학습

먼저 사용할 PC에서 작은 설정으로 검증한다.

```bash
bash command/Linux/train_linux.sh gpu --num-envs 64 --iterations 5 --seed 42
```

GPU 모드는 환경 수와 업데이트 횟수를 명시해야 한다. 검증 후 GPU 메모리와 실행 속도를 보면서 값을 조정한다. GPU는 표시되는 첫 번째 장치를 사용하며, 필요하면 실행 앞에 `CUDA_VISIBLE_DEVICES=0`처럼 지정한다. 매번 새 정책에서 학습을 시작한다.

## 결과 파일

실행할 때마다 `logging/data/training/` 아래에 새 실행 폴더가 만들어진다. 터미널에 출력되는 경로에서 `train.log`, `params/`, `model_*.pt`를 확인할 수 있다. 진행 중 로그를 보려면 출력된 `train.log`에 `tail -f`를 실행한다. W&B 기록은 오프라인으로 저장된다. `.training/`은 Git에 포함하지 않는다.

## 학습한 정책을 MuJoCo에서 실행

실행 폴더에서 사용할 `model_*.pt`를 고른다. 아래 예시의 경로를 실제 체크포인트 경로로 바꾼다.

```bash
bash command/Linux/export_policy.sh logging/data/training/RUN/model_24.pt
bash command/Linux/run_policy.sh logging/data/training/RUN/model_24.onnx
```

변환 결과는 기본으로 체크포인트 옆에 저장된다. 재생은 팀 모델의 `scene.xml`을 열고 기본 전진 명령을 0.10 m/s로 설정한다. 이 씬은 학습에 쓰는 발 접촉 모델과 같은 팀 로봇에 머리와 몸통의 바닥 접촉도 포함한다. X11 화면 연결이나 실행 중인 noVNC 화면이 필요하다. VS Code의 터미널에서 실행하고 `Ctrl+C`로 종료한다. 실물 적용 전에는 별도로 실물 런타임과 액추에이터·센서 매핑을 확인해야 한다.

## 시뮬레이션 로그 수집

```bash
bash command/Linux/evaluate_policy.sh logging/data/training/RUN/model_24.onnx --seed 42 --seed 43
```

Viewer 없이 정지·전진 추론을 각각 실행한다. 몸통 자세, 발 접촉력, 관절 목표·실제 각도·토크를 `logging/data/evaluation/`에 기록한다. 명령의 `RUN`과 모델 번호는 실제 파일에 맞춰 바꾼다.

시드 지정, 학습 지표, 정지·전진 재생 CSV는 [실험 로그 안내](../../logging/README.md)를 참고한다.
