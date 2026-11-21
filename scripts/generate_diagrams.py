#!/usr/bin/env python3
"""
Generate blog.sungmin.me-styled architecture diagrams (SVG, monotone, borderless tonal flow).
Matches the typography and calm monochrome palette of blog.sungmin.me:
  - Canvas: #ffffff (clean, no outer frame border since MarkdownRenderer adds 1px subtle border & 8px radius)
  - Soft tonal surfaces: #f6f7f9, #eef0f3, #101216 (dark highlight), #ffffff
  - Ink: #101216 (primary), #525866 (secondary), #8b92a1 (muted)
  - Font: 'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif
"""

from pathlib import Path
import argparse
import html

def esc(d: dict) -> dict:
    return {k: html.escape(v, quote=False) for k, v in d.items()}

FONT_SANS = "'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

SVG_STYLE = f"""
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#101216"/>
    </marker>
    <marker id="arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#6b7280"/>
    </marker>
    <marker id="arrow-white" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#ffffff"/>
    </marker>
    <style>
      .eyebrow {{ font: 600 11px {FONT_MONO}; fill: #6b7280; letter-spacing: 0.08em; }}
      .title {{ font: 700 24px {FONT_SANS}; fill: #101216; letter-spacing: -0.02em; }}
      .subtitle {{ font: 400 13.5px {FONT_SANS}; fill: #525866; }}
      .zone-label {{ font: 600 12px {FONT_MONO}; fill: #525866; letter-spacing: 0.04em; }}
      .node-title {{ font: 600 14.5px {FONT_SANS}; fill: #101216; }}
      .node-desc {{ font: 400 12.5px {FONT_SANS}; fill: #525866; }}
      .node-mono {{ font: 500 11.5px {FONT_MONO}; fill: #374151; }}
      .dark-title {{ font: 600 14.5px {FONT_SANS}; fill: #ffffff; }}
      .dark-desc {{ font: 400 12.5px {FONT_SANS}; fill: #d1d5db; }}
      .dark-mono {{ font: 500 11.5px {FONT_MONO}; fill: #e5e7eb; }}
      .tag {{ font: 500 11px {FONT_MONO}; fill: #374151; }}
      .edge-label {{ font: 500 11.5px {FONT_SANS}; fill: #374151; }}
      .surface {{ fill: #f6f7f9; }}
      .surface-alt {{ fill: #eef0f3; }}
      .card {{ fill: #ffffff; }}
      .card-dark {{ fill: #101216; }}
      .pill {{ fill: #ffffff; }}
      .pill-muted {{ fill: #e5e7eb; }}
      .line {{ fill: none; stroke: #101216; stroke-width: 1.6; marker-end: url(#arrow); }}
      .line-muted {{ fill: none; stroke: #6b7280; stroke-width: 1.4; stroke-dasharray: 5 4; marker-end: url(#arrow-muted); }}
      .divider {{ stroke: #e5e7eb; stroke-width: 1; }}
    </style>
  </defs>
"""


def build_architecture_svg(lang: str) -> str:
    if lang == "ko":
        t = {
            "eyebrow": "ARCHITECTURE · DISAGGREGATED COMPUTE & INTELLIGENT STORAGE",
            "title": "AlloyDB for PostgreSQL 분리형 스토리지 및 컬럼형 엔진 구조",
            "subtitle": "컴퓨트 노드는 WAL 레코드만 전송하고, 페이지 구체화와 다중 영역 내구성은 스토리지 계층이 전담한다.",
            "compute_zone": "COMPUTE TIER · STATELESS POSTGRESQL 16 NODES",
            "primary_title": "Primary 인스턴스",
            "primary_sub": "OLTP 쓰기 · 읽기 · 쿼리 플래너",
            "primary_b1": "PostgreSQL Executor & Buffer Pool",
            "primary_b2": "Ultra-Fast Cache (로컬 NVMe 블록 캐시)",
            "primary_b3": "Columnar Engine (SIMD 벡터 스캔)",
            "read_title": "Read Pool (최대 20노드)",
            "read_sub": "공유 스토리지 기반 수평 읽기 확장",
            "read_b1": "동일 스토리지 볼륨 참조 (데이터 복제 없음)",
            "read_b2": "WAL 메타데이터 수신으로 버퍼 무효화",
            "read_b3": "독립 Columnar Engine으로 OLAP 분리",
            "wal_label": "WAL 마이크로 델타만 전송",
            "wal_sub": "8 KB 더티 페이지 플러시 제거",
            "read_label": "페이지 온디맨드 조회",
            "read_sub_arrow": "LSN 기준 일관성 읽기",
            "storage_zone": "INTELLIGENT STORAGE TIER · LOG PROCESSING SERVICE + COLOSSUS",
            "lps_title": "분산 Log Processing Service (LPS)",
            "lps_desc": "WAL 레코드를 샤드별 스토리지 노드가 비동기 적용해 8 KB 블록을 지속 구체화",
            "lps_tag1": "체크포인트 폭주 제거",
            "lps_tag2": "Full-Page Write 불필요",
            "lps_tag3": "백그라운드 블록 재구성",
            "col_title": "Colossus 기반 다중 영역 분산 스토리지",
            "col_desc": "리전 내 3개 영역에 WAL 및 데이터 블록을 동기 복제하여 영역 장애 시에도 데이터 무손실 유지",
            "col_tag1": "자동 확장 (최대 128 TiB)",
            "col_tag2": "초고속 페일오버 (로그 리플레이 생략)",
            "col_tag3": "지속 백업 & PITR",
        }
    else:
        t = {
            "eyebrow": "ARCHITECTURE · DISAGGREGATED COMPUTE & INTELLIGENT STORAGE",
            "title": "AlloyDB for PostgreSQL Disaggregated Storage & Columnar Architecture",
            "subtitle": "Compute nodes ship WAL delta records only; block materialization and multi-zone durability run in the storage tier.",
            "compute_zone": "COMPUTE TIER · STATELESS POSTGRESQL 16 NODES",
            "primary_title": "Primary Instance",
            "primary_sub": "OLTP writes · reads · query planner",
            "primary_b1": "PostgreSQL Executor & Buffer Pool",
            "primary_b2": "Ultra-Fast Cache (local NVMe block cache)",
            "primary_b3": "Columnar Engine (SIMD vectorized scan)",
            "read_title": "Read Pool (up to 20 nodes)",
            "read_sub": "Horizontal read scale over shared storage",
            "read_b1": "Reads shared volume (no storage duplication)",
            "read_b2": "WAL metadata stream invalidates stale buffers",
            "read_b3": "Dedicated Columnar Engine isolates OLAP",
            "wal_label": "WAL delta stream only",
            "wal_sub": "No 8 KB dirty-page flushes",
            "read_label": "On-demand page fetch",
            "read_sub_arrow": "LSN-consistent block reads",
            "storage_zone": "INTELLIGENT STORAGE TIER · LOG PROCESSING SERVICE + COLOSSUS",
            "lps_title": "Distributed Log Processing Service (LPS)",
            "lps_desc": "Sharded storage nodes continuously apply WAL records to materialize 8 KB PostgreSQL pages",
            "lps_tag1": "No checkpoint I/O storms",
            "lps_tag2": "No full-page writes",
            "lps_tag3": "Offloaded page reconstruction",
            "col_title": "Regional Multi-Zone Colossus Storage",
            "col_desc": "Synchronously persists WAL and data shards across regional zones before commit acknowledgment",
            "col_tag1": "Auto-scaling up to 128 TiB",
            "col_tag2": "Fast failover without WAL replay",
            "col_tag3": "Continuous backup & PITR",
        }

    t = esc(t)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="710" viewBox="0 0 1120 710" role="img" aria-label="{t['title']}">
{SVG_STYLE}
  <rect width="1120" height="710" fill="#ffffff"/>

  <!-- Header -->
  <text x="48" y="48" class="eyebrow">{t['eyebrow']}</text>
  <text x="48" y="80" class="title">{t['title']}</text>
  <text x="48" y="106" class="subtitle">{t['subtitle']}</text>

  <!-- Compute Tier Container (soft borderless fill) -->
  <rect x="48" y="132" width="1024" height="236" rx="16" class="surface"/>
  <text x="72" y="160" class="zone-label">{t['compute_zone']}</text>

  <!-- Primary Instance -->
  <rect x="72" y="176" width="468" height="172" rx="12" class="card"/>
  <text x="94" y="205" class="node-title">{t['primary_title']}</text>
  <text x="94" y="225" class="node-desc">{t['primary_sub']}</text>
  <rect x="94" y="240" width="424" height="28" rx="7" class="surface"/>
  <text x="108" y="259" class="node-mono">{t['primary_b1']}</text>
  <rect x="94" y="274" width="424" height="28" rx="7" class="surface"/>
  <text x="108" y="293" class="node-mono">{t['primary_b2']}</text>
  <rect x="94" y="308" width="424" height="28" rx="7" class="card-dark"/>
  <text x="108" y="327" class="dark-mono">{t['primary_b3']}</text>

  <!-- Read Pool -->
  <rect x="580" y="176" width="468" height="172" rx="12" class="card"/>
  <text x="602" y="205" class="node-title">{t['read_title']}</text>
  <text x="602" y="225" class="node-desc">{t['read_sub']}</text>
  <rect x="602" y="240" width="424" height="28" rx="7" class="surface"/>
  <text x="616" y="259" class="node-mono">{t['read_b1']}</text>
  <rect x="602" y="274" width="424" height="28" rx="7" class="surface"/>
  <text x="616" y="293" class="node-mono">{t['read_b2']}</text>
  <rect x="602" y="308" width="424" height="28" rx="7" class="surface-alt"/>
  <text x="616" y="327" class="node-mono">{t['read_b3']}</text>

  <!-- Connectors between Compute and Storage -->
  <line x1="306" y1="368" x2="306" y2="424" class="line"/>
  <rect x="190" y="379" width="232" height="34" rx="8" class="pill"/>
  <text x="306" y="394" text-anchor="middle" class="edge-label">{t['wal_label']}</text>
  <text x="306" y="408" text-anchor="middle" class="node-desc" style="font-size:11px">{t['wal_sub']}</text>

  <line x1="814" y1="424" x2="814" y2="368" class="line-muted"/>
  <rect x="706" y="379" width="216" height="34" rx="8" class="pill"/>
  <text x="814" y="394" text-anchor="middle" class="edge-label">{t['read_label']}</text>
  <text x="814" y="408" text-anchor="middle" class="node-desc" style="font-size:11px">{t['read_sub_arrow']}</text>

  <!-- Storage Tier Container -->
  <rect x="48" y="428" width="1024" height="248" rx="16" class="surface"/>
  <text x="72" y="456" class="zone-label">{t['storage_zone']}</text>

  <!-- LPS Band -->
  <rect x="72" y="472" width="976" height="92" rx="12" class="card"/>
  <text x="94" y="498" class="node-title">{t['lps_title']}</text>
  <text x="94" y="518" class="node-desc">{t['lps_desc']}</text>
  <rect x="94" y="528" width="190" height="26" rx="13" class="surface"/>
  <text x="189" y="545" text-anchor="middle" class="tag">{t['lps_tag1']}</text>
  <rect x="296" y="528" width="190" height="26" rx="13" class="surface"/>
  <text x="391" y="545" text-anchor="middle" class="tag">{t['lps_tag2']}</text>
  <rect x="498" y="528" width="190" height="26" rx="13" class="surface"/>
  <text x="593" y="545" text-anchor="middle" class="tag">{t['lps_tag3']}</text>

  <!-- Colossus Band (dark monochrome anchor) -->
  <rect x="72" y="574" width="976" height="88" rx="12" class="card-dark"/>
  <text x="94" y="600" class="dark-title">{t['col_title']}</text>
  <text x="94" y="620" class="dark-desc">{t['col_desc']}</text>
  <rect x="94" y="630" width="210" height="24" rx="12" fill="#232730"/>
  <text x="199" y="646" text-anchor="middle" class="dark-mono">{t['col_tag1']}</text>
  <rect x="316" y="630" width="230" height="24" rx="12" fill="#232730"/>
  <text x="431" y="646" text-anchor="middle" class="dark-mono">{t['col_tag2']}</text>
  <rect x="558" y="630" width="180" height="24" rx="12" fill="#232730"/>
  <text x="648" y="646" text-anchor="middle" class="dark-mono">{t['col_tag3']}</text>
</svg>
"""


def build_write_path_svg(lang: str) -> str:
    if lang == "ko":
        t = {
            "eyebrow": "STORAGE I/O PATH · WRITE AMPLIFICATION COMPARISON",
            "title": "표준 PostgreSQL(Cloud SQL)과 AlloyDB의 쓰기 경로 차이",
            "subtitle": "체크포인트 시점의 8 KB 풀 페이지 기록과 더티 버퍼 플러시 여부가 쓰기 지연 변동성을 가른다.",
            "left_hdr": "표준 PostgreSQL (Cloud SQL · PD-SSD)",
            "left_sub": "모놀리식 버퍼 관리 + 블록 스토리지 I/O 증폭",
            "l1": "1. XLogInsert() · WAL + Full-Page Image 기록",
            "l1_d": "체크포인트 이후 첫 수정 페이지는 8 KB 전체를 WAL에 기록",
            "l2": "2. BufferSync() · 체크포인트 더티 페이지 대량 플러시",
            "l2_d": "shared_buffers 내 수정된 8 KB 힙·인덱스 블록을 순차/랜덤 디스크 기록",
            "l3": "3. OS Page Cache & PD-SSD · 복제 I/O 및 fsync 대기",
            "l3_d": "동시 WAL 쓰기와 체크포인트 플러시가 디스크 대역폭과 IOPS를 경합",
            "right_hdr": "AlloyDB for PostgreSQL (분산 LPS)",
            "right_sub": "로그 중심 스토리지 · 컴퓨트 계층 블록 플러시 생략",
            "r1": "1. WAL 델타 레코드만 네트워크 전송",
            "r1_d": "8 KB 풀 페이지 이미지 없이 변경분(Redo 델타)만 스토리지 계층으로 스트리밍",
            "r2": "2. 다중 영역 WAL 내구성 확보 즉시 커밋 응답",
            "r2_d": "컴퓨트 노드는 CheckPointBuffers() 디스크 플러시 부하를 겪지 않음",
            "r3": "3. Log Processing Service가 비동기 페이지 구체화",
            "r3_d": "샤드별 스토리지 노드가 WAL을 병렬 적용해 최신 8 KB 블록 버전을 유지",
        }
    else:
        t = {
            "eyebrow": "STORAGE I/O PATH · WRITE AMPLIFICATION COMPARISON",
            "title": "Write Path Comparison: Standard PostgreSQL vs AlloyDB",
            "subtitle": "Eliminating 8 KB full-page writes and checkpoint dirty-buffer flushes removes write-latency spikes.",
            "left_hdr": "Standard PostgreSQL (Cloud SQL · PD-SSD)",
            "left_sub": "Monolithic buffer flush + block-device write amplification",
            "l1": "1. XLogInsert() writes WAL + 8 KB Full-Page Images",
            "l1_d": "First page edit after each checkpoint emits the entire 8 KB page to prevent torn pages",
            "l2": "2. BufferSync() flushes dirty 8 KB heap & index blocks",
            "l2_d": "Checkpointer and bgwriter push dirty shared_buffers pages to persistent disk",
            "l3": "3. OS Page Cache & PD-SSD IOPS contention",
            "l3_d": "WAL fsync, checkpoint writes, and autovacuum compete for the same block-device queue",
            "right_hdr": "AlloyDB for PostgreSQL (Distributed LPS)",
            "right_sub": "Log-centric storage · zero dirty-page writes from compute",
            "r1": "1. Ship compact WAL delta records only",
            "r1_d": "No 8 KB full-page images; compute sends minimal redo deltas over the network",
            "r2": "2. Acknowledge commit on multi-zone WAL durability",
            "r2_d": "Compute avoids checkpoint write storms because dirty pages never flush over network",
            "r3": "3. Log Processing Service materializes pages asynchronously",
            "r3_d": "Sharded storage nodes apply WAL in parallel to maintain up-to-date 8 KB page versions",
        }

    t = esc(t)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="520" viewBox="0 0 1120 520" role="img" aria-label="{t['title']}">
{SVG_STYLE}
  <rect width="1120" height="520" fill="#ffffff"/>

  <text x="48" y="48" class="eyebrow">{t['eyebrow']}</text>
  <text x="48" y="80" class="title">{t['title']}</text>
  <text x="48" y="106" class="subtitle">{t['subtitle']}</text>

  <!-- Left column: Standard PG -->
  <rect x="48" y="132" width="496" height="352" rx="16" class="surface"/>
  <text x="72" y="164" class="node-title">{t['left_hdr']}</text>
  <text x="72" y="184" class="node-desc">{t['left_sub']}</text>

  <rect x="72" y="204" width="448" height="72" rx="10" class="card"/>
  <text x="90" y="232" class="node-title" style="font-size:13.5px">{t['l1']}</text>
  <text x="90" y="254" class="node-desc" style="font-size:12px">{t['l1_d']}</text>

  <line x1="296" y1="276" x2="296" y2="298" class="line-muted"/>

  <rect x="72" y="302" width="448" height="72" rx="10" class="card"/>
  <text x="90" y="330" class="node-title" style="font-size:13.5px">{t['l2']}</text>
  <text x="90" y="352" class="node-desc" style="font-size:12px">{t['l2_d']}</text>

  <line x1="296" y1="374" x2="296" y2="396" class="line-muted"/>

  <rect x="72" y="400" width="448" height="66" rx="10" class="surface-alt"/>
  <text x="90" y="426" class="node-title" style="font-size:13.5px">{t['l3']}</text>
  <text x="90" y="447" class="node-desc" style="font-size:12px">{t['l3_d']}</text>

  <!-- Right column: AlloyDB -->
  <rect x="576" y="132" width="496" height="352" rx="16" class="surface"/>
  <text x="600" y="164" class="node-title">{t['right_hdr']}</text>
  <text x="600" y="184" class="node-desc">{t['right_sub']}</text>

  <rect x="600" y="204" width="448" height="72" rx="10" class="card"/>
  <text x="618" y="232" class="node-title" style="font-size:13.5px">{t['r1']}</text>
  <text x="618" y="254" class="node-desc" style="font-size:12px">{t['r1_d']}</text>

  <line x1="824" y1="276" x2="824" y2="298" class="line"/>

  <rect x="600" y="302" width="448" height="72" rx="10" class="card"/>
  <text x="618" y="330" class="node-title" style="font-size:13.5px">{t['r2']}</text>
  <text x="618" y="352" class="node-desc" style="font-size:12px">{t['r2_d']}</text>

  <line x1="824" y1="374" x2="824" y2="396" class="line"/>

  <rect x="600" y="400" width="448" height="66" rx="10" class="card-dark"/>
  <text x="618" y="426" class="dark-title" style="font-size:13.5px">{t['r3']}</text>
  <text x="618" y="447" class="dark-desc" style="font-size:12px">{t['r3_d']}</text>
</svg>
"""


def build_columnar_svg(lang: str) -> str:
    if lang == "ko":
        t = {
            "eyebrow": "EXECUTION ENGINE · POSTGRESQL PLANNER HOOK + VECTORIZED COLUMNAR SCAN",
            "title": "AlloyDB 컬럼형 엔진의 쿼리 실행 및 하이브리드 스캔 경로",
            "subtitle": "PostgreSQL 플래너 훅이 비용 기반으로 행 스캔과 벡터 컬럼 스캔을 선택하고, 최신 변경분은 행 스토어와 병합한다.",
            "s1": "SQL 쿼리 진입",
            "s1_d": "Parser → Rewrite → Planner",
            "s2": "set_rel_pathlist_hook",
            "s2_d": "비용 모델 비교: Seq/Index Scan vs Columnar CustomPath",
            "b_left": "행 기반 경로 (OLTP · 고선택도 조회)",
            "b_left_1": "B-Tree Index Scan / Heap Fetch",
            "b_left_2": "소수 레코드 포인트 조회 시 기본 경로 유지",
            "b_right": "컬럼 기반 경로 (Custom Scan · columnar scan)",
            "b_right_1": "1. Columnar Unit 메타데이터(Min/Max)로 블록 단위 프루닝",
            "b_right_2": "2. 필요한 컬럼만 메모리에서 SIMD 벡터 필터링·집계",
            "b_right_3": "3. 컬럼 스토어 미반영 최신 튜플은 행 스토어(Heap)에서 병합 스캔",
            "out": "PostgreSQL Parallel Gather / Hash Join / Finalize Aggregate로 통합 반환",
        }
    else:
        t = {
            "eyebrow": "EXECUTION ENGINE · POSTGRESQL PLANNER HOOK + VECTORIZED COLUMNAR SCAN",
            "title": "AlloyDB Columnar Engine Planning & Hybrid Scan Path",
            "subtitle": "PostgreSQL planner hooks cost-compare row vs vectorized columnar paths and merge recent row-store deltas for freshness.",
            "s1": "Incoming SQL Query",
            "s1_d": "Parser → Rewrite → Planner",
            "s2": "set_rel_pathlist_hook",
            "s2_d": "Cost comparison: Seq/Index Scan vs Columnar CustomPath",
            "b_left": "Row-Oriented Path (OLTP · selective lookups)",
            "b_left_1": "B-Tree Index Scan / Heap Fetch",
            "b_left_2": "Keeps native index path for point queries",
            "b_right": "Columnar Path (Custom Scan · columnar scan)",
            "b_right_1": "1. Skip irrelevant Columnar Units using min/max zone-map metadata",
            "b_right_2": "2. Evaluate filters and aggregates via SIMD over projected columns only",
            "b_right_3": "3. Merge recent uncolumnarized tuples from row-store heap (MVCC consistent)",
            "out": "Feeds results directly into native PostgreSQL Parallel Gather / Hash Join / Finalize Aggregate",
        }

    t = esc(t)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="530" viewBox="0 0 1120 530" role="img" aria-label="{t['title']}">
{SVG_STYLE}
  <rect width="1120" height="530" fill="#ffffff"/>

  <text x="48" y="48" class="eyebrow">{t['eyebrow']}</text>
  <text x="48" y="80" class="title">{t['title']}</text>
  <text x="48" y="106" class="subtitle">{t['subtitle']}</text>

  <!-- Step 1 & Step 2 -->
  <rect x="48" y="132" width="320" height="68" rx="12" class="surface"/>
  <text x="72" y="160" class="node-title">{t['s1']}</text>
  <text x="72" y="182" class="node-mono">{t['s1_d']}</text>

  <line x1="368" y1="166" x2="424" y2="166" class="line"/>

  <rect x="428" y="132" width="644" height="68" rx="12" class="surface-alt"/>
  <text x="452" y="160" class="node-mono" style="font-size:14px;font-weight:700;fill:#101216">{t['s2']}</text>
  <text x="452" y="182" class="node-desc">{t['s2_d']}</text>

  <!-- Branch arrows -->
  <path d="M 560 200 V 226 H 244 V 248" class="line-muted"/>
  <path d="M 760 200 V 248" class="line"/>

  <!-- Left branch: Row path -->
  <rect x="48" y="252" width="392" height="164" rx="16" class="surface"/>
  <text x="72" y="284" class="node-title">{t['b_left']}</text>
  <rect x="72" y="302" width="344" height="42" rx="9" class="card"/>
  <text x="88" y="328" class="node-mono">{t['b_left_1']}</text>
  <rect x="72" y="354" width="344" height="42" rx="9" class="card"/>
  <text x="88" y="380" class="node-desc">{t['b_left_2']}</text>

  <!-- Right branch: Columnar path -->
  <rect x="464" y="252" width="608" height="164" rx="16" class="surface"/>
  <text x="488" y="284" class="node-title">{t['b_right']}</text>
  <rect x="488" y="298" width="560" height="32" rx="8" class="card"/>
  <text x="504" y="319" class="node-desc" style="fill:#101216">{t['b_right_1']}</text>
  <rect x="488" y="336" width="560" height="32" rx="8" class="card-dark"/>
  <text x="504" y="357" class="dark-desc" style="fill:#ffffff">{t['b_right_2']}</text>
  <rect x="488" y="374" width="560" height="32" rx="8" class="card"/>
  <text x="504" y="395" class="node-desc" style="fill:#101216">{t['b_right_3']}</text>

  <!-- Merge arrows -->
  <path d="M 244 416 V 448" class="line-muted"/>
  <path d="M 760 416 V 448" class="line"/>

  <!-- Bottom unified bar -->
  <rect x="48" y="452" width="1024" height="50" rx="12" class="card-dark"/>
  <text x="560" y="482" text-anchor="middle" class="dark-mono">{t['out']}</text>
</svg>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    for lang in ("ko", "en"):
        (out / f"alloydb-architecture-{lang}.svg").write_text(build_architecture_svg(lang), encoding="utf-8")
        (out / f"write-path-comparison-{lang}.svg").write_text(build_write_path_svg(lang), encoding="utf-8")
        (out / f"columnar-engine-flow-{lang}.svg").write_text(build_columnar_svg(lang), encoding="utf-8")
    print(f"Generated 6 architecture SVGs in {out}")


if __name__ == "__main__":
    main()
