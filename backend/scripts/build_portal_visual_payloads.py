import csv
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(
    r"D:\桌面\大二比赛\中国国际大学生创新大赛（2026）\农业数据 新\碳源碳汇页面资料包_20260425\05_前端交付包_全国西南页面数据"
)
OUTPUT_ROOT = ROOT / "backend" / "src" / "main" / "resources" / "portal"
PAYLOAD_VERSION = "2026-04-26-v2"


def read_csv(*parts):
    path = DATA_ROOT.joinpath(*parts)
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def f2(value):
    return round(float(value), 2)


def norm_indicator(name):
    return (
        name.replace(" (千公顷)", "")
        .replace(" (万吨)", "")
        .replace(" (吨)", "")
        .replace("产量", "")
        .replace("播种面积", "")
        .replace("使用量", "")
    )


def build_carbon_map_payload():
    trend_rows = read_csv("全国页", "全国粮食生产碳排放总量_1997_2020_已校验.csv")
    map_rows = read_csv("全国页", "全国省级粮食生产碳排放_1997_2020_已校验.csv")
    source_rows = read_csv("全国页", "图3_2020全国省级碳排放来源结构_TOP10.csv")
    io_rows = read_csv("全国页", "图4_全国投入产出变化_精选指标.csv")
    eff_rows = read_csv("全国页", "图5_全国农业碳效代理指标_长表.csv")
    farm_rows = read_csv("全国页", "图6_FAOSTAT_farm_gate温室气体构成_2018_2023.csv")

    trend_years = [int(r["year"]) for r in trend_rows]
    trend_values = [f2(r["china_total_1e4t"]) for r in trend_rows]
    trend_growth = [None if not r["china_growth_pct"] else round(float(r["china_growth_pct"]), 2) for r in trend_rows]
    latest_total = trend_values[-1]
    base_total = trend_values[0]
    peak_year, peak_value = max(zip(trend_years, trend_values), key=lambda x: x[1])

    map_years = sorted({int(r["year"]) for r in map_rows})
    map_values_by_year = {}
    province_ranking_2020 = []
    for year in map_years:
        rows = [r for r in map_rows if int(r["year"]) == year]
        data = [
            {"name": r["province_cn"], "value": f2(r["grain_carbon_emission_1e4t"])}
            for r in rows
        ]
        map_values_by_year[str(year)] = sorted(data, key=lambda x: x["value"], reverse=True)
        if year == 2020:
            province_ranking_2020 = map_values_by_year[str(year)][:10]

    source_provinces = [r["province_cn"] for r in source_rows]
    source_series = [
        {
            "name": "农资投入",
            "key": "material_input",
            "values": [f2(r["material_input"]) for r in source_rows],
        },
        {
            "name": "土地利用",
            "key": "land_use",
            "values": [f2(r["land_use"]) for r in source_rows],
        },
        {
            "name": "秸秆焚烧",
            "key": "straw_burning",
            "values": [f2(r["straw_burning"]) for r in source_rows],
        },
        {
            "name": "水稻生长过程",
            "key": "rice_growth_process",
            "values": [f2(r["rice_growth_process"]) for r in source_rows],
        },
    ]

    io_by_indicator = defaultdict(dict)
    for row in io_rows:
        io_by_indicator[row["indicator"]][int(row["year"])] = float(row["value"])
    io_years = sorted({int(r["year"]) for r in io_rows})
    io_series = []
    for indicator, year_map in io_by_indicator.items():
        base_year = min(year_map)
        base_value = year_map[base_year]
        io_series.append(
            {
                "name": indicator,
                "shortName": norm_indicator(indicator),
                "years": io_years,
                "indexValues": [
                    round((year_map[y] / base_value) * 100, 2) if y in year_map else None
                    for y in io_years
                ],
                "rawValues": [round(year_map[y], 2) if y in year_map else None for y in io_years],
            }
        )

    eff_by_metric = defaultdict(dict)
    for row in eff_rows:
        eff_by_metric[row["metric"]][int(row["year"])] = float(row["value"])
    eff_years = sorted({int(r["year"]) for r in eff_rows})
    eff_series = []
    for metric, year_map in eff_by_metric.items():
        eff_series.append(
            {
                "name": metric.split("_")[0],
                "unit": metric.split("_", 1)[1] if "_" in metric else "",
                "years": eff_years,
                "values": [round(year_map[y], 4) if y in year_map else None for y in eff_years],
            }
        )

    farm_by_element = defaultdict(dict)
    for row in farm_rows:
        farm_by_element[row["Element"]][int(row["Year"])] = float(row["Value"])
    farm_years = sorted({int(r["Year"]) for r in farm_rows})
    latest_farm_year = max(farm_years)
    farm_series = []
    latest_shares = []
    label_map = {
        "Emissions Share (CO2)": "CO2",
        "Emissions Share (CH4)": "CH4",
        "Emissions Share (N2O)": "N2O",
    }
    for element, year_map in farm_by_element.items():
        short = label_map.get(element, element)
        values = [round(year_map[y], 2) if y in year_map else None for y in farm_years]
        farm_series.append({"name": short, "years": farm_years, "values": values})
        latest_shares.append({"name": short, "value": round(year_map[latest_farm_year], 2)})

    return {
        "payloadVersion": PAYLOAD_VERSION,
        "pageTitle": "全国粮食生产碳排放可视化",
        "mapYears": map_years,
        "summary": {
            "latestYear": trend_years[-1],
            "latestEmissionWanTon": latest_total,
            "growthSince1997Pct": round((latest_total / base_total - 1) * 100, 2),
            "peakYear": peak_year,
            "peakEmissionWanTon": peak_value,
            "latestFarmGateYear": latest_farm_year,
        },
        "charts": {
            "nationalTrend": {
                "years": trend_years,
                "emissionWanTon": trend_values,
                "growthPct": trend_growth,
            },
            "provinceMap": {
                "years": map_years,
                "valuesByYear": map_values_by_year,
            },
            "topSource2020": {
                "provinces": source_provinces,
                "series": source_series,
            },
            "provinceRanking2020": province_ranking_2020,
            "inputOutputIndex": {
                "baseYear": min(io_years),
                "years": io_years,
                "series": io_series,
            },
            "efficiencyProxy": {
                "years": eff_years,
                "series": eff_series,
            },
            "farmGateShares": {
                "years": farm_years,
                "series": farm_series,
                "latestShares": latest_shares,
            },
        },
    }


def reshape_region_indicator(rows, year_key="year"):
    years = sorted({int(r[year_key]) for r in rows})
    indicators = []
    regions = []
    values_by_year = {}
    for row in rows:
        if row["indicator"] not in indicators:
            indicators.append(row["indicator"])
        if row["region"] not in regions:
            regions.append(row["region"])
    for year in years:
        year_obj = {}
        year_rows = [r for r in rows if int(r[year_key]) == year]
        for region in regions:
            year_obj[region] = {}
        for row in year_rows:
            year_obj[row["region"]][row["indicator"]] = f2(row["value"])
        values_by_year[str(year)] = year_obj
    return years, regions, indicators, values_by_year


def build_carbon_sink_payload():
    emission_rows = read_csv("西南页", "图1图2_西南四省市粮食生产碳排放与来源结构.csv")
    crop_rows = read_csv("西南页", "图3_西南主要农作物产量_推荐作物.csv")
    area_rows = read_csv("西南页", "图4_西南主要农作物播种面积_推荐作物.csv")
    efficiency_rows = read_csv("西南页", "图5_西南碳效象限图_可用底表_仅投入产值部分.csv")
    livestock_rows = read_csv("西南页", "图6_西南畜产品产量_推荐指标.csv")

    regions = ["重庆", "四川", "贵州", "云南"]
    emission_years = sorted({int(r["year"]) for r in emission_rows})
    emission_by_year = {}
    structure_by_year = {}
    for year in emission_years:
        year_rows = [r for r in emission_rows if int(r["year"]) == year]
        emission_by_year[str(year)] = [
            {"name": r["province_cn"], "value": f2(r["grain_carbon_emission_1e4t"])}
            for r in year_rows
        ]
        structure_by_year[str(year)] = {
            r["province_cn"]: {
                "农资投入": f2(r["material_input"]),
                "土地利用": f2(r["land_use"]),
                "秸秆焚烧": f2(r["straw_burning"]),
                "水稻生长过程": f2(r["rice_growth_process"]),
            }
            for r in year_rows
        }

    crop_years, _, crop_indicators, crop_values = reshape_region_indicator(crop_rows)
    area_years, _, area_indicators, area_values = reshape_region_indicator(area_rows)
    livestock_years, _, livestock_indicators, livestock_values = reshape_region_indicator(livestock_rows)

    eff_years = sorted({int(r["year"]) for r in efficiency_rows})
    eff_points = {}
    for year in eff_years:
        year_rows = [r for r in efficiency_rows if int(r["year"]) == year]
        eff_points[str(year)] = [
            {
                "region": r["region"],
                "fertilizer": f2(r["fertilizer_10k_ton"]),
                "output": f2(r["agri_output_100m_yuan"]),
                "ratio": round(float(r["单位农业产值化肥投入_万吨每亿元"]), 4),
            }
            for r in year_rows
        ]

    latest_crop_year = max(crop_years)
    latest_livestock_year = max(livestock_years)
    latest_eff_year = max(eff_years)
    latest_source_year = max(emission_years)
    latest_area_year = max(area_years)

    crop_total = round(
        sum(
            crop_values[str(latest_crop_year)][region].get(indicator, 0.0)
            for region in regions
            for indicator in crop_indicators
        ),
        2,
    )
    area_total = round(
        sum(
            area_values[str(latest_area_year)][region].get(indicator, 0.0)
            for region in regions
            for indicator in area_indicators
        ),
        2,
    )
    livestock_total = round(
        sum(
            livestock_values[str(latest_livestock_year)][region].get("肉类产量 (万吨)", 0.0)
            for region in regions
        ),
        2,
    )
    best_eff = min(eff_points[str(latest_eff_year)], key=lambda x: x["ratio"])
    total_emission = round(sum(x["value"] for x in emission_by_year[str(latest_source_year)]), 2)

    return {
        "payloadVersion": PAYLOAD_VERSION,
        "pageTitle": "西南农业系统碳汇基础与碳效可视化",
        "focusRegions": regions,
        "emissionYears": emission_years,
        "cropYears": crop_years,
        "areaYears": area_years,
        "livestockYears": livestock_years,
        "efficiencyYears": eff_years,
        "summary": {
            "latestCropYear": latest_crop_year,
            "latestCropYieldWanTon": crop_total,
            "latestAreaYear": latest_area_year,
            "latestAreaKha": area_total,
            "latestLivestockYear": latest_livestock_year,
            "latestLivestockWanTon": livestock_total,
            "latestEmissionYear": latest_source_year,
            "latestEmissionWanTon": total_emission,
            "bestEfficiencyYear": latest_eff_year,
            "bestEfficiencyRegion": best_eff["region"],
            "bestEfficiencyRatio": best_eff["ratio"],
        },
        "charts": {
            "emissionComparison": {
                "years": emission_years,
                "regions": regions,
                "valuesByYear": emission_by_year,
            },
            "emissionStructure": {
                "years": emission_years,
                "regions": regions,
                "valuesByYear": structure_by_year,
            },
            "cropYield": {
                "years": crop_years,
                "regions": regions,
                "indicators": crop_indicators,
                "valuesByYear": crop_values,
            },
            "sowingArea": {
                "years": area_years,
                "regions": regions,
                "indicators": area_indicators,
                "valuesByYear": area_values,
            },
            "efficiencyScatter": {
                "years": eff_years,
                "pointsByYear": eff_points,
            },
            "livestock": {
                "years": livestock_years,
                "regions": regions,
                "indicators": livestock_indicators,
                "valuesByYear": livestock_values,
            },
        },
    }


def main():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    carbon_map = build_carbon_map_payload()
    carbon_sink = build_carbon_sink_payload()
    (OUTPUT_ROOT / "carbon-map-payload.json").write_text(
        json.dumps(carbon_map, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUTPUT_ROOT / "carbon-sink-payload.json").write_text(
        json.dumps(carbon_sink, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("generated", OUTPUT_ROOT / "carbon-map-payload.json")
    print("generated", OUTPUT_ROOT / "carbon-sink-payload.json")


if __name__ == "__main__":
    main()
