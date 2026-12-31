# 우리 팀 마이크로덕 강화학습용 로봇 파일

3D 모델(2026-12-31)로 만든 MuJoCo(MJCF) 파일이다. [microduck_rl](https://github.com/pollen-robotics/microduck_rl) 커밋 `5cb94ac` 기준이고, 링크와 관절, 서보 이름이 같아서 그대로 바꿔 끼울 수 있다.

## 먼저 눈으로 보기 (GPU 필요 없음)

```
pip install mujoco
python -m mujoco.viewer --mjcf=src/mjlab_microduck/robot/microduck/scene.xml
```

정책이 없으므로 재생하면 넘어지는 것이 정상이다.

## 학습하기 (Linux, NVIDIA GPU, uv 필요)

```
git clone https://github.com/pollen-robotics/microduck_rl
cd microduck_rl
git checkout 5cb94ac
```

이 폴더의 `src`를 `microduck_rl` 위에 덮어쓴다. 원본 메시는 지우지 않는다. 그다음:

```
uv sync
uv run train Mjlab-Velocity-Flat-MicroDuck --env.scene.num-envs 4096
```

롤러스케이트(Rollers) 과제는 원본 로봇을 그대로 쓴다. `derive_variant.py`는 다시 실행하지 않는다. 롤러 모델과 달라서 검사에서 멈춘다.

## 학습 전에 꼭 맞출 것

| 항목 | 지금 값 | 할 일 |
|---|---|---|
| 서보 전압 | 원본 값 6.5~8.2 V (배터리 직결) | 5 V 강압을 쓰면 `microduck_constants.py`의 `vin_range`, `vin_min`을 낮춘다 |
| 서보 기어 | 고관절 pitch, 무릎, 목 pitch는 금속 기어 | 모두 플라스틱 기어면 학습 명령 앞에 `MICRODUCK_PLASTIC_GEARS=1`을 붙인다 |
| 무게 | 추정 855 g | 조립 후 재서 고친다 (`weights.csv`) |
| IMU 방향 | 몸통 축과 같다고 둠 | 실물 코드에서 BNO085 축을 x 앞, y 왼쪽, z 위로 바꾼다 |

## 무게의 근거

- 출력 부품: 부피, 벽 수, 채움으로 계산한 추정값
- 서보, 배터리, 보드: 3D 모델에 적힌 값. 실제로 잰 값이 아니다
- 베어링: 크기로 추정 (모델에는 모두 5 g으로 적혀 있으나 작은 베어링은 그럴 수 없다)
- 빠진 것: 서보 케이블, 다리와 목의 볼트 대부분, C-C 케이블, 커패시터, 강압 모듈

## 파일

- `robot_walk.xml`: 걷기
- `robot_groundcontact.xml`: 일어서기, 앉기
- `robot_allcollisions.xml`: 모든 부품이 부딪히는 원본. 다른 파일은 여기서 만들었다
- `*_backlash.xml`: 기어 유격 포함
- `scene*.xml`: 바닥과 기본 자세 포함. 볼 때는 이 파일을 연다

## 라이선스

XML 구조는 microduck_rl(Apache-2.0)을 고친 것이다. 메시는 Pollen Robotics의 부품을 고친 것을 포함하므로 CC BY-NC-SA 4.0(출처 표시, 비영리, 같은 조건)을 따른다.
