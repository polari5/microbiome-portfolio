# 음원 악보 변환기 (Audio → Sheet Music)

음악 파일을 올리면 브라우저 안에서 AI가 음을 인식해 오선보로 그려 주는 단일 페이지 도구입니다.

- 음 인식 (Pitch detection): Spotify **Basic Pitch** 모델 (TensorFlow.js, Apache-2.0) — `model/`, `basic-pitch.js`(esbuild 번들)
- 후처리: 빠르기(BPM) 자동 추정, 박자 양자화(Quantization), 조성 추정(Krumhansl–Schmuckler), 피아노 2단 / 멜로디 표기
- 악보 렌더링: abcjs (ABC notation) — ABC 코드를 복사해 MuseScore 등에 붙여넣기 가능

실행: 이 폴더를 정적 서버로 띄우고 `index.html`을 엽니다 (예: `python3 -m http.server`).
