# bmw-evo-id5-carplay-advanced-6wa

**HUD만 있는 BMW 6WA**(계기판 화면 없이 HUD만 있는 차, 예: F30 320d)에서 CarPlay 길 안내를 HUD에 띄우기 위해 고친 포크입니다.

- 원본: [PirouetteFlip의 CarPlay Advanced](https://github.com/PirouetteFlip/bmw-evo-id6-carplay-advanced-6wb) v3.0 기준
- 최신 버전: **v3.0.01** — 설치 파일은 [릴리즈](https://github.com/sgh430/bmw-evo-id5-carplay-advanced-6wa/releases)에서 받으세요
- 라이선스: 원본과 같은 PolyForm Noncommercial 1.0.0 ([LICENSE](LICENSE), [NOTICE](NOTICE))
- 원본 README 전체는 [README.upstream.md](README.upstream.md)에 백업해 두었습니다. 기능 설명, 메뉴, 문제 해결은 그쪽을 보세요.

[설치](#설치) · [6WA 핵심 사항](#6wa-핵심-사항) · [변경 요약](#v2901부터-v3001까지-수정-요약) · [알려진 제한](#알려진-제한) · [변경 기록](CHANGELOG.md) · **[English](#english)**

## 설치

- **이미 설치된 차(v1.5 이상)**: 릴리즈 zip을 풀어 `CPA_own_v3.0.01` 폴더를 USB 맨 위에 두고, 차에서 **Media/Radio → CarPlay Advanced Settings → Install update from USB**를 누르세요. 컴퓨터는 필요 없습니다.
- **처음 설치**: [설치 안내서](docs/install/INSTALL.md)를 따라 하세요.
- 설치한 뒤 메뉴의 **Setup > Car and HUD type**에서 **BMW 6WA**를 고르세요. 다음 CarPlay 연결부터 적용됩니다.
- 설치 전에 백업과 되돌릴 zip(이전 버전)을 준비하세요. v3.0.01은 원본 v3.0 반영판으로, 실차 확인 전입니다.

> **주의.** 개인이 자기 차 한 대에서 쓰려고 만든 것입니다. 본인 소유 차량에서, 본인 책임으로만 쓰십시오. 헤드유닛·차량·보증에 생기는 일은 전부 설치한 사람의 책임이며, 어떤 보증도 없습니다 ([LICENSE](LICENSE)). 운전 중에는 조작하지 마십시오.

## 6WA 핵심 사항

이 레포는 계기판 화면 없이 **HUD만 있는 6WA**(예: F30 320d)에서 실차로 확인하며 고친 포크입니다. 업스트림 v3.0을 기준으로 합니다.

**실차에서 확인한 핵심 사항**

- **터미널은 82/00 하나뿐**입니다. 6WB처럼 계기판(82/00)과 HUD(82/02)가 나뉘어 있지 않아, 단속카메라 경고 때는 화면 전체가 순정 경고에 양보해야 합니다.
- **차선 칸 09/0a는 184×17**, **정션뷰 칸 0x13/0x14는 250×116**, **화살표 그림 버퍼는 126×77**입니다. 컬러 그림은 정션뷰 칸에만 전시되고, 그림은 248×77을 y=22에 그려 길 이름과 속도계를 피합니다. 6WB 비트맵 칸 2c/2d는 없습니다.
- **경고 중에는 칸 켜기/끄기(204) 호출을 보내지 않습니다.** 같은 터미널에서 204를 보내면 순정 내비가 한 번만 그린 카메라 그림이 지워졌습니다. 그림 칸은 RemoveAll로만 비우고 프레임은 켠 채 둡니다.
- **차선은 비트맵 아래 배경에서 계속 그려 둡니다.** 비트맵 모드에서는 차선이 그림 안에만 있어, 경고가 그림을 비켜나게 하면 차선이 사라졌습니다. 숨은 차선 칸에 현재 차선을 계속 최신으로 그려 두면 경고 때 이미 그 자리에 있습니다.
- **그림 전송은 타입 2 한 판**입니다. 타입 4는 이 차에서 응답이 없었고(3초 무응답 후 자동 복귀), 타입 0 조각 전송은 한 장에 약 2.3초, 타입 1 한 판은 약 0.45초, 타입 2 한 판은 평균 약 0.4초였습니다. 거부·무응답이면 타입 1 한 판 → 438바이트 조각 → 타입 0 순으로 자동 복귀합니다. 작은 호출(텍스트, 켜기/끄기)은 타입 0 그대로입니다.
- **거리 숫자만 바뀔 때 그림 간격은 700ms**입니다. 한 판 전송이 최대 약 0.64초까지 걸린 것을 보고 여유를 둔 값입니다.
- **경고 후 비트맵 복귀 대기는 2초**(v2.9.18, 스위치 `hud_bar_quiet` 1~30초)입니다. 1초였던 v2.9.17에서는 복귀한 뒤 순정 경고 마무리가 늦게 글자 칸을 꺼서, 길 이름·현재 위치 글자가 사라지는 일이 있었습니다.

## v2.9.01부터 v3.0.01까지 수정 요약

| 버전 | 수정 |
| --- | --- |
| v2.9.01 | 경고 때 HUD가 비지 않게 차선을 남기고 카메라 그림을 지우지 않음. 미리 켠 길 안내 재요청 추가 |
| v2.9.02 | 경고 시작 때 순정 그림 몰림이 차선 표시를 막던 것을 풀고, 경고 중 204 호출을 아예 보내지 않음 |
| v2.9.03 | 차선을 비트맵 아래 숨은 칸에 배경으로 계속 그려 둠 |
| v2.9.04 | 그림 조각을 타입 4로 시험 (이 차에서는 무응답, 자동 복귀 확인) |
| v2.9.05 | 그림 조각을 타입 1(MOST High)로 전송 |
| v2.9.06 | 그림 전체를 타입 1 한 판으로 전송 |
| v2.9.07 | 거리 전용 그림 간격 900ms → 700ms. 폴리곤 거리바가 0에서 사라지지 않던 것 수정 |
| v2.9.08 | 무경로 정리 후 차선 칸 쌍 기록이 복원되지 않아 배경 차선이 멈추던 것 수정 |
| v2.9.09 | 그림을 타입 2 한 판으로 먼저 전송 |
| v2.9.10 | 경고 후 비트맵 복귀 대기 3초 → 2초 |
| v2.9.11 | 만료 없는 HUD 차선 캐시 제거. 현재 차선만 그리고, 없으면 양쪽 칸을 비움 |
| v2.9.12 | 연결 직후 경로가 끝나고 안 돌아오면 5초/60초에 재요청 (최대 두 번) |
| v2.9.13 | 안내 종료 직후 경고가 오면 이전 차선이 전시될 수 있던 것 수정 |
| v2.9.14 | 비트맵 전송 중 경고가 시작되면 그 tick의 텍스트·visibility가 경고 속으로 나가지 않게 재확인 |
| v2.9.15 | 미리 켠 내비 재요청에서 Stop을 빼고 Start만 전송 |
| v2.9.17 | 경고 후 비트맵 복귀 대기 2초 → 1초. README에 6WA 핵심 사항과 이 요약 추가 (v2.9.16은 폐기된 시험판) |
| v2.9.18 | 경고 후 비트맵 복귀 대기 1초 → 2초로 되돌림 (복귀 후 순정 마무리가 글자 칸을 끄는 문제) |
| v3.0.01 | 원본 v3.0 반영 (HUD 기어 표시 beta, 6WA 밤 색, HUD·계기판 따로, 화살표 잘림 수정). 포크 수정 유지, 그림 전송은 타입 2 먼저 |

자세한 내용은 [변경 기록](CHANGELOG.md)을 보세요.

## 알려진 제한

- 내비를 미리 켜 둔 상태로 연결하면 길 안내가 잠깐 떴다가 사라지는 문제가 아직 해결되지 않았습니다.
- CarPlay는 단속카메라 정보를 차로 보내지 않습니다. 카메라 경고는 순정 내비의 것을 그대로 씁니다.
- 경고 중 차선 그림이 바뀔 때 지우고 다시 그리는 깜빡임이 보입니다. 칸을 바꾸면 카메라 그림이 지워질 수 있어 그대로 두었습니다.
- 회전교차로 출구 방향을 보내지 않는 내비 앱에서는 출구가 직진(12시 방향)으로 그려집니다.

## 라이선스

원본과 같은 **PolyForm Noncommercial License 1.0.0**입니다. 비상업 목적으로만 쓸 수 있습니다. [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 함께 보십시오. BMW, Apple, 네이버와는 관계가 없습니다.

원본 기능 전체 설명은 [README.upstream.md](README.upstream.md)를 보세요.

---

<a id="english"></a>

## English

A fork adapted to show CarPlay directions on the HUD of a **BMW 6WA with HUD only** (no cluster display, e.g. an F30 320d).

- Upstream: [PirouetteFlip's CarPlay Advanced](https://github.com/PirouetteFlip/bmw-evo-id6-carplay-advanced-6wb), based on v3.0
- Latest version: **v3.0.01** — get the install file from the [releases](https://github.com/sgh430/bmw-evo-id5-carplay-advanced-6wa/releases)
- License: PolyForm Noncommercial 1.0.0, the same as upstream ([LICENSE](LICENSE), [NOTICE](NOTICE))
- The full upstream README is kept in [README.upstream.md](README.upstream.md); see it for the feature descriptions, the menu and troubleshooting.

### Install

- **Already installed (v1.5 or later)**: unzip the release, put the `CPA_own_v3.0.01` folder at the top of a USB stick, and in the car choose **Media/Radio → CarPlay Advanced Settings → Install update from USB**. No computer needed.
- **First install**: follow the [install guide](docs/install/INSTALL.md).
- After installing, choose **BMW 6WA** under **Setup > Car and HUD type** in the menu. It applies from the next CarPlay connection.
- Prepare a backup and a rollback zip (the previous version) before installing. v3.0.01 merges upstream v3.0 and is not yet verified in the car.

> **Caution.** Made by one person for their own car. Use it only in a car you own, at your own risk. Anything that happens to the head unit, the car or its warranty is the installer's responsibility, with no warranty of any kind ([LICENSE](LICENSE)). Do not operate it while driving.

### HUD-only 6WA essentials

This repository is a fork checked in a car with a **6WA and a HUD only, no cluster display** (an F30 320d), based on upstream v3.0.

**Core facts found in the car**

- **One terminal only, 82/00.** Unlike a 6WB (cluster 82/00, HUD 82/02), the whole display must yield to the factory speed-camera warning.
- **Lane cells 09/0a are 184x17, junction-view cells 0x13/0x14 are 250x116, and the arrow picture buffer is 126x77.** Colour pictures show only in the junction cells; the picture is 248x77 at y=22, clear of the street name and the speedometer. There are no 6WB bitmap cells 2c/2d.
- **No visibility (204) calls while a warning holds.** On this single terminal a 204 erases the camera picture the factory navigation drew once. The picture cell is emptied with RemoveAll only and the frame is left on.
- **The lanes are kept drawn in the background under the bitmap.** In bitmap mode the lanes live only inside the picture, so a warning pushing the picture aside took the lanes with it. Keeping the current lanes up to date in the hidden lane cell leaves them already in place for the warning.
- **The picture goes as transmission type 2 in one call.** Type 4 got no answer in this car (3 s, then automatic fallback); type 0 segments took about 2.3 s a picture, type 1 one shot about 0.45 s, type 2 one shot about 0.4 s on average. Refusal or no answer falls back to type 1 one shot, then 438-byte segments, then type 0. Small calls (texts, visibility) stay type 0.
- **Distance-only pictures are throttled to 700 ms**, sized from the slowest one-shot transfer seen (about 0.64 s) with margin.
- **Bitmap return after a warning waits 2 s** for the factory texts to go quiet (v2.9.18; switch `hud_bar_quiet`, 1-30 s). At 1 s (v2.9.17) the factory warning's late clean-up sometimes turned the text cell off after the return, taking the street name or the current-location text with it.

### Fork changes, v2.9.01 to v3.0.01

| Version | Change |
| --- | --- |
| v2.9.01 | Lanes stay and the camera picture is left alone during a warning; pre-started guidance re-ask added |
| v2.9.02 | The factory burst at a warning's start no longer blocks the lanes; no 204 calls at all during a warning |
| v2.9.03 | Lanes kept drawn in the hidden cell under the bitmap |
| v2.9.04 | Picture segments tried as type 4 (no answer in this car; fallback verified) |
| v2.9.05 | Picture segments as type 1 (MOST High) |
| v2.9.06 | Whole picture in one type 1 call |
| v2.9.07 | Distance-only interval 900 ms to 700 ms; polygon distance bar no longer stays at 0 |
| v2.9.08 | Lane pair record restored after the no-route clear, so background lanes do not stay stopped |
| v2.9.09 | Picture as type 2 in one call first |
| v2.9.10 | Bitmap return wait 3 s to 2 s |
| v2.9.11 | Non-expiring HUD lane cache removed; current lanes only, both cells emptied when none |
| v2.9.12 | Route ending soon after the connection is re-asked at 5 s and 60 s (at most twice) |
| v2.9.13 | Stale lanes from a just-ended guidance can no longer show in a warning |
| v2.9.14 | A warning starting mid-upload no longer receives that tick's texts or visibility calls |
| v2.9.15 | Pre-started re-asks send Start only, no Stop |
| v2.9.17 | Bitmap return wait 2 s to 1 s; these notes added to the README (v2.9.16 was a dropped trial) |
| v2.9.18 | Bitmap return wait back from 1 s to 2 s (late factory clean-up turned the text cell off after the return) |
| v3.0.01 | Upstream v3.0 merged (gear on the HUD beta, 6WA night colour, HUD/cluster separate, clipped-arrow fix); fork changes kept, picture as type 2 first |

Details: [CHANGELOG.en.md](CHANGELOG.en.md).

### Known limitations

- Guidance started on the phone before connecting still appears briefly and then disappears.
- CarPlay does not send speed-camera information to the car; the warning is the factory navigation's own.
- When the lane set changes during a warning, the erase-and-redraw flicker is visible. Switching cells could erase the camera picture, so it is left as is.
- With navigation apps that send no roundabout exit direction, exits are drawn as straight ahead (12 o'clock).

### License

**PolyForm Noncommercial License 1.0.0**, the same as upstream; noncommercial use only. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Not affiliated with BMW, Apple or NAVER.

For the full upstream feature descriptions, see [README.upstream.md](README.upstream.md).
