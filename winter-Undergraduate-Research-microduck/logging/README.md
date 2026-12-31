# 마이크로덕 실험 로그

Linux 학습 환경을 설치한 뒤, 프로젝트 루트에서 예시 명령을 실행한다.

## PPO 학습 기록

```bash
bash command/Linux/train_linux.sh gpu --num-envs 64 --iterations 25 --seed 42
```

새 실행마다 `experiment_logging/data/training/` 안에 별도 폴더가 생긴다. 기본 시드는 42다. `--seed` 값은 PPO 실행 설정과 학습 환경 초기화에 함께 사용한다.

| 파일 | 내용 |
|---|---|
| `metadata.json` | 시드, 태스크, 팀 보행 XML 해시, 공식 코드 커밋, 의존성 잠금 파일 해시 |
| `train.log`, `params/` | 실행 로그와 PPO·환경 설정 |
| `events.out.tfevents.*` | 업데이트 중에 기록되는 TensorBoard 지표 |
| `training_metrics.csv` | 학습 종료 후 저장되는 업데이트별 지표 |
| `model_*.pt` | PPO 체크포인트 |

진행 중에는 터미널에 출력된 `train.log`를 `tail -f`로 보거나, 별도 터미널에서 아래 명령으로 TensorBoard를 띄운다. 컨테이너에서는 VS Code에서 포트 6006을 비공개로 포워딩한다.

```bash
.training/venv/bin/python -I -m tensorboard.main --logdir experiment_logging/data/training --host 127.0.0.1
```

우선 `Train/mean_episode_length`, `Episode_Termination/fell_over`, `Metrics/twist/error_vel_xy`, `Episode_Reward/upright`를 함께 본다. 종료 지표는 라이브러리가 기록한 값을 보존하므로 백분율로 해석할 때는 집계 단위를 확인한다.

## 같은 체크포인트를 정지·전진 조건에서 비교

```bash
bash command/Linux/export_policy.sh experiment_logging/data/training/RUN/model_24.pt
bash command/Linux/evaluate_policy.sh experiment_logging/data/training/RUN/model_24.onnx --seed 42 --seed 43
```

`RUN`을 실제 실행 폴더 이름으로 바꾼다. 평가 명령은 Viewer 없이 팀의 지면 접촉 씬에서 실행된다. 시드마다 속도 명령을 0.0과 0.10 m/s로 각각 주고, 기본 8초간 시뮬레이션한다. 초기 자세는 고정하고 BAM 명령 지연의 난수에 시드를 적용한다. 학습 시드와 재생 시드는 각각 기록하며, GPU 학습의 완전한 재현성을 보장하지는 않는다.

`experiment_logging/data/evaluation/`에 정책과 Scene 해시, 조건별 50 Hz CSV, 요약표 `summary.csv`를 저장한다. CSV에는 몸통 높이·피치·기울기, 양발 수직 접촉력, 무게중심, 관절별 목표·지연된 목표·실제 각도·모터 토크가 들어 있다. 월드 X 방향 지지 범위는 해당 시점에 바닥을 누르는 발 접촉점의 최솟값과 최댓값이다. 발 접촉이 없으면 빈 값으로 남긴다. 평가에서는 몸통의 위쪽 축이 수직에서 처음 60° 기운 시점을 넘어짐으로 기록한다.

훈련과 평가 결과는 로컬 `data/` 아래에 두고 Git에서 제외한다. 팀원과 비교할 때는 필요한 CSV와 `metadata.json`을 함께 공유한다. 이전에 `.training/runs/`에 생성된 파일은 그 위치에서 계속 사용할 수 있다.
