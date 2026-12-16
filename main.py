# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
from datetime import datetime

import config

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    
    
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            if "~" in 원값:
                시작, 끝 = (datetime.strptime(시각.strip(), "%H:%M")
                            for 시각 in 원값.split("~"))
                경과분 = (끝.hour * 60 + 끝.minute -
                          시작.hour * 60 - 시작.minute) % (24 * 60)
                if 경과분 % 60:
                    raise ValueError("정수 시간으로 표현할 수 없는 구간")
                값 = 경과분 // 60
            else:
                값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {"합계": {}, "건수": {}, "최댓값": {}}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과["합계"]:
            결과["합계"][분류] = 0
            결과["건수"][분류] = 0
            결과["최댓값"][분류] = 값

        결과["합계"][분류] = 결과["합계"][분류] + 값
        결과["건수"][분류] = 결과["건수"][분류] + 1
        if 값 > 결과["최댓값"][분류]:
            결과["최댓값"][분류] = 값

    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print(제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    결과 = 묶기(남김)

    표_찍기("[분류별 합계]", 결과["합계"], 단위)
    표_찍기("[분류별 건수]", 결과["건수"], "건")
    표_찍기("[분류별 최댓값]", 결과["최댓값"], 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

def 기간_이름(날짜, 단위):
    """날짜를 받아 "2026-04"(월) 또는 "2026-W15"(주) 같은 이름으로 바꾼다."""
    if 단위 == "월":
        return 날짜[:7]
    연, 주, _ = datetime.strptime(날짜, "%Y-%m-%d").isocalendar()
    return "%d-W%02d" % (연, 주)


def 기간별_비교(남김, 단위):
    """(날짜, 구분, 시간) 목록을 받아 기간별 하루 평균 수면시간을 돌려준다."""
    합계 = {}
    날짜들 = {}
    for 날짜, 구분, 값 in 남김:
        기간 = 기간_이름(날짜, 단위)
        합계[기간] = 합계.get(기간, 0) + 값
        날짜들.setdefault(기간, set()).add(날짜)
    결과 = {}
    for 기간 in sorted(합계):
        결과[기간] = round(합계[기간] / len(날짜들[기간]), 1)
    return 결과

def 그래프_저장(비교, 경로="월별_수면.png"):
    """기간별 하루 평균 수면시간을 막대그래프 이미지로 저장한다."""
    plt.figure()
    plt.bar(list(비교.keys()), list(비교.values()))
    plt.title("월별 하루 평균 수면시간")
    plt.ylabel("시간")
    plt.savefig(경로, dpi=150, bbox_inches="tight")
    plt.close()

def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    for 단위 in ["주", "월"]:
        비교 = 기간별_비교(남김, 단위)
        print("\n[%s별 하루 평균 수면시간]" % 단위)
        for 기간, 평균 in 비교.items():
            print("  %-9s %.1f 시간" % (기간, 평균))

        그래프_저장(기간별_비교(남김, "월"))
    print("\n그래프를 월별_수면.png 로 저장했습니다.")

if __name__ == "__main__":
    main()

