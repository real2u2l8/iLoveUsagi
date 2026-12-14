# 장면 폴더

각 장면은 `scenes/<이름>/` 아래에 둡니다. 루트에서 다음 명령으로 새 폴더를 만들 수 있습니다.

```sh
python tools/import_gif.py dance.gif morning-dance --width 132 --title "Morning Dance"
python run.py --list
python run.py morning-dance --once
```

`--width`는 가로 문자 수입니다. 기본값은 132이며 10~512 사이로 지정합니다. 도구는 글자의 세로 길이를 가로의 두 배로 계산합니다. GIF의 프레임별 시간을 읽으며 시간이 없거나 0이면 100ms를 사용합니다. 압축을 풀었을 때 64MiB를 초과하면 폭이나 재생 구간을 줄이세요.

## 파일 형식

- `scene.json`은 제목, 가로·세로 크기와 프레임별 재생 시간(ms)을 담습니다.
- `frames.rgb.zlib`은 프레임 순서대로 RGB 3바이트 픽셀을 왼쪽 위부터 행 단위로 이어 붙인 뒤 zlib으로 압축한 파일입니다.
- `README.md`와 `preview.gif`는 선택 사항입니다. 재생에 쓰이지 않습니다.

두 프레임으로 구성된 장면의 설정 예시입니다.

```json
{
  "title": "Morning Dance",
  "width": 132,
  "height": 42,
  "delays_ms": [70, 60]
}
```

파자마 파티의 선택 설정인 `close_up`은 분홍 배경이 시작하고 끝나는 프레임 번호입니다. `audience`는 관객 색을 강조할 영역으로 시작 프레임, 위쪽 행, 왼쪽 열, 오른쪽 경계 열 순서입니다. 번호는 0부터 시작하며 끝 경계는 포함하지 않습니다. 다른 장면에는 기본적으로 이 설정을 생략합니다.
