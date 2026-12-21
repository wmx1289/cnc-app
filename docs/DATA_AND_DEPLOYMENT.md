# CNC 앱 데이터·배포·복구 안내

## 저장 경로

- 기본 실행: 앱 파일이 있는 폴더 아래 `data/`, `backup/`, `inbox/`, `all_data/`를 사용합니다.
- Streamlit Community Cloud: 기본 경로는 `/tmp/cnc-app`이며 재시작·재배포 시 유지된다고 보장할 수 없습니다.
- `CNC_DATA_DIR`를 설정하면 데이터 루트 경로를 지정할 수 있습니다.
- `CNC_BACKUP_DIR`를 설정하면 백업 경로를 별도로 지정할 수 있습니다.

## SQLite 운영 주의

SQLite 파일 하나를 여러 PC가 동시에 쓰도록 네트워크 드라이브나 동기화 폴더에 두지 마세요. 각 설치는 자체 로컬 DB를 사용하고, 여러 PC의 실시간 공동 편집이 필요하면 관리형 PostgreSQL 등 서버 DB로 이전해야 합니다.

## 백업

앱은 기존 DB가 있을 때 실행 초기 단계에서 SQLite 온라인 백업 API로 일일 스냅샷을 생성합니다. 백업은 `PRAGMA integrity_check`가 `ok`인지 확인한 뒤 최종 파일명으로 이동하며, 자동 백업은 최근 30개만 유지합니다. 수동 백업도 동일한 온라인 백업 API를 사용합니다.

## 복구 절차

1. 앱을 종료하고 DB에 쓰는 모든 인스턴스를 중지합니다.
2. 복구할 백업 파일을 별도 임시 위치에 복사합니다.
3. `python -c "import sqlite3; c=sqlite3.connect('snapshot.db'); print(c.execute('PRAGMA integrity_check').fetchone())"`로 무결성을 확인합니다.
4. 현재 DB를 별도 이름으로 보존한 뒤 검증된 스냅샷을 복구합니다.
5. 주요 화면과 데이터 건수를 확인한 후 서비스를 재개합니다.

운영 DB의 유일한 사본에 복구 테스트를 수행하지 마세요.
