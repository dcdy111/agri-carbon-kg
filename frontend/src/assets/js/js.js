import * as echarts from "echarts";
import "@/assets/chinaMap/js/china.js";

const PROVINCE_CENTER = {
  北京: [116.46, 39.92],
  天津: [117.2, 39.13],
  河北: [114.48, 38.03],
  山西: [112.53, 37.87],
  内蒙古: [111.65, 40.82],
  辽宁: [123.38, 41.8],
  吉林: [125.35, 43.88],
  黑龙江: [126.63, 45.75],
  上海: [121.48, 31.22],
  江苏: [118.78, 32.04],
  浙江: [120.19, 30.26],
  安徽: [117.27, 31.86],
  福建: [119.3, 26.08],
  江西: [115.89, 28.68],
  山东: [117.0, 36.65],
  河南: [113.65, 34.76],
  湖北: [114.31, 30.52],
  湖南: [113.0, 28.21],
  广东: [113.23, 23.16],
  广西: [108.33, 22.84],
  海南: [110.35, 20.02],
  重庆: [106.54, 29.59],
  四川: [104.06, 30.67],
  贵州: [106.71, 26.57],
  云南: [102.73, 25.04],
  西藏: [91.11, 29.97],
  陕西: [108.95, 34.27],
  甘肃: [103.73, 36.03],
  青海: [101.74, 36.56],
  宁夏: [106.27, 38.47],
  新疆: [87.68, 43.77],
};

function getPayload() {
  if (typeof window === "undefined") return {};
  return window.__PORTAL_CARBON_MAP__ || {};
}

function useChart(id) {
  const el = document.getElementById(id);
  if (!el) return null;
  return echarts.getInstanceByDom(el) || echarts.init(el);
}

function bindResize(chart) {
  if (!chart || chart.__carbonResizeBound) return;
  const handler = () => chart.resize();
  window.addEventListener("resize", handler);
  chart.__carbonResizeBound = handler;
  chart.resize();
  setTimeout(() => chart.resize(), 120);
  setTimeout(() => chart.resize(), 420);
}

function tooltipPosition(point, params, dom, rect, size) {
  const [x, y] = point;
  const [boxWidth, boxHeight] = size.contentSize || [0, 0];
  const [viewWidth, viewHeight] = size.viewSize || [0, 0];
  const gap = 14;

  let left = x + gap;
  let top = y + gap;

  if (left + boxWidth > viewWidth - gap) {
    left = x - boxWidth - gap;
  }
  if (left < gap) {
    left = gap;
  }

  if (top + boxHeight > viewHeight - gap) {
    top = y - boxHeight - gap;
  }
  if (top < gap) {
    top = gap;
  }

  return [left, top];
}

function shortName(name) {
  return name
    .replace(" (千公顷)", "")
    .replace(" (万吨)", "")
    .replace(" (吨)", "")
    .replace("每万吨粮食对应", "")
    .replace("农用", "")
    .replace("使用量", "")
    .replace("有效灌溉面积", "灌溉面积")
    .replace("化肥施用折纯量", "化肥折纯")
    .replace("塑料薄膜", "农膜");
}

function formatValue(value, digits = 1) {
  const number = Number(value || 0);
  return Number.isFinite(number) ? number.toFixed(digits) : "0.0";
}

function bindAutoTooltip(chart, seriesIndex, dataLength, delay = 2200, showTip = false) {
  if (!chart || !dataLength) return;
  if (chart.__carbonTipTimer) clearInterval(chart.__carbonTipTimer);
  let currentIndex = -1;
  const tick = () => {
    chart.dispatchAction({ type: "downplay", seriesIndex });
    currentIndex = (currentIndex + 1) % dataLength;
    chart.dispatchAction({ type: "highlight", seriesIndex, dataIndex: currentIndex });
    if (showTip) {
      chart.dispatchAction({ type: "showTip", seriesIndex, dataIndex: currentIndex });
    }
  };
  tick();
  chart.__carbonTipTimer = setInterval(tick, delay);
}

function initTrendChart(payload) {
  const chart = useChart("echart1");
  if (!chart) return;
  const trend = payload.charts?.nationalTrend || {};
  chart.setOption({
    tooltip: {
      trigger: "axis",
      formatter(params) {
        const year = params?.[0]?.axisValueLabel || "";
        const total = params?.[0]?.data ?? 0;
        const growth = params?.[1]?.data;
        return [
          `<strong>${year}年</strong>`,
          `粮食生产碳排放：${formatValue(total, 2)} 万吨`,
          `年度增速：${growth == null ? "—" : `${formatValue(growth, 2)}%`}`,
        ].join("<br/>");
      },
    },
    legend: {
      top: 8,
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 10 },
      data: ["碳排放总量", "同比增速"],
    },
    grid: { left: "8%", right: "10%", top: 58, bottom: 26, containLabel: true },
    xAxis: {
      type: "category",
      data: trend.years || [],
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisLabel: { color: "rgba(255,255,255,.68)", fontSize: 10 },
      axisTick: { show: false },
    },
    yAxis: [
      {
        type: "value",
        name: "万吨",
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
        axisLabel: { color: "rgba(255,255,255,.62)", fontSize: 10 },
      },
      {
        type: "value",
        name: "%",
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { color: "rgba(255,255,255,.55)", fontSize: 10 },
      },
    ],
    series: [
      {
        name: "碳排放总量",
        type: "bar",
        barWidth: "50%",
        data: trend.emissionWanTon || [],
        itemStyle: {
          borderRadius: [4, 4, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#39d7ff" },
            { offset: 1, color: "#0f7bff" },
          ]),
        },
        markPoint: {
          symbol: "circle",
          symbolSize: 26,
          itemStyle: { color: "#ffe36c" },
          label: { color: "#04111f", fontSize: 10, formatter: "最新" },
          data: trend.years?.length
            ? [
                {
                  coord: [
                    trend.years[trend.years.length - 1],
                    trend.emissionWanTon?.[trend.emissionWanTon.length - 1] || 0,
                  ],
                },
              ]
            : [],
        },
      },
      {
        name: "同比增速",
        type: "line",
        yAxisIndex: 1,
        smooth: true,
        showSymbol: true,
        symbolSize: 5,
        data: trend.growthPct || [],
        lineStyle: { color: "#ffde72", width: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(255,222,114,.25)" },
            { offset: 1, color: "rgba(255,222,114,0)" },
          ]),
        },
      },
    ],
  });
  bindResize(chart);
}

function initInputOutputChart(payload) {
  const chart = useChart("echart2");
  if (!chart) return;
  const io = payload.charts?.inputOutputIndex || {};
  const colors = ["#2fd3c4", "#58b3ff", "#ffb347", "#9b7dff"];
  const legendData = (io.series || []).map((item) => item.shortName || shortName(item.name));
  chart.setOption({
    tooltip: {
      trigger: "axis",
      formatter(params) {
        const year = params?.[0]?.axisValueLabel || "";
        const lines = [`<strong>${year}年（2016=100）</strong>`];
        params.forEach((item) => {
          lines.push(`${item.marker}${item.seriesName}：${formatValue(item.data, 1)}`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 10,
      left: "center",
      icon: "roundRect",
      itemWidth: 12,
      itemHeight: 8,
      itemGap: 8,
      width: "88%",
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 9 },
      data: legendData,
    },
    grid: { left: "9%", right: "6%", top: 78, bottom: 22, containLabel: true },
    xAxis: {
      type: "category",
      data: io.years || [],
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisLabel: { color: "rgba(255,255,255,.68)" },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: (io.series || []).map((item, index) => ({
      name: legendData[index],
      type: "line",
      smooth: true,
      showSymbol: false,
      data: item.indexValues || [],
      lineStyle: { width: 2, color: colors[index % colors.length] },
      itemStyle: { color: colors[index % colors.length] },
    })),
  });
  bindResize(chart);
}

function initFarmGateDonuts(payload) {
  const farmGate = payload.charts?.farmGateShares || {};
  const latest = farmGate.latestShares || [];
  const colorMap = {
    CO2: "#41d0ff",
    CH4: "#6dff9b",
    N2O: "#ffcc66",
  };
  ["fb1", "fb2", "fb3"].forEach((id, idx) => {
    const chart = useChart(id);
    if (!chart) return;
    const item = latest[idx] || { name: "—", value: 0 };
    chart.setOption({
      title: {
        text: `${item.value || 0}%`,
        subtext: `${item.name} 占比`,
        left: "center",
        top: "34%",
        textStyle: { color: "#fff", fontSize: 18, fontWeight: 600 },
        subtextStyle: { color: "rgba(255,255,255,.62)", fontSize: 12 },
      },
      tooltip: {
        trigger: "item",
        formatter(params) {
          if (params.name === "其他") return "";
          return `${farmGate.year || ""}年 ${params.name}：${formatValue(params.value, 1)}%`;
        },
      },
      series: [
        {
          type: "pie",
          radius: ["55%", "72%"],
          center: ["50%", "46%"],
          silent: true,
          label: { show: false },
          data: [
            {
              value: item.value || 0,
              name: item.name,
              itemStyle: { color: colorMap[item.name] || "#41d0ff" },
            },
            {
              value: Math.max(0, 100 - (item.value || 0)),
              name: "其他",
              itemStyle: { color: "rgba(255,255,255,.08)" },
            },
          ],
        },
      ],
    });
    bindResize(chart);
  });
}

function initEfficiencyChart(payload) {
  const chart = useChart("echart4");
  if (!chart) return;
  const efficiency = payload.charts?.efficiencyProxy || {};
  const colors = ["#3ed1ff", "#7bffb2", "#ffd56a"];
  const aliasMap = {
    "每万吨粮食对应化肥投入": "化肥投入强度",
    "每万吨粮食对应有效灌溉面积": "灌溉面积强度",
    "每万吨粮食对应农膜使用量": "农膜使用强度",
  };
  const legendData = (efficiency.series || []).map((item) => aliasMap[item.name] || item.name);
  chart.setOption({
    tooltip: {
      trigger: "axis",
      formatter(params) {
        const year = params?.[0]?.axisValueLabel || "";
        const lines = [`<strong>${year}年</strong>`];
        params.forEach((item) => {
          lines.push(`${item.marker}${item.seriesName}：${formatValue(item.data, 2)}`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 10,
      left: "center",
      icon: "circle",
      itemWidth: 10,
      itemHeight: 8,
      itemGap: 8,
      width: "92%",
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 9 },
      data: legendData,
    },
    grid: { left: "9%", right: "6%", top: 78, bottom: 22, containLabel: true },
    xAxis: {
      type: "category",
      data: efficiency.years || [],
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.68)" },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: (efficiency.series || []).map((item, index) => ({
      name: legendData[index],
      type: "line",
      smooth: true,
      showSymbol: false,
      data: item.values || [],
      lineStyle: { color: colors[index % colors.length], width: 2 },
      itemStyle: { color: colors[index % colors.length] },
    })),
  });
  bindResize(chart);
}

function initSourceChart(payload) {
  const chart = useChart("echart5");
  if (!chart) return;
  const source = payload.charts?.topSource2020 || {};
  const colors = ["#36c7ff", "#59e0a6", "#ffc96b", "#9e85ff"];
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const province = params?.[0]?.axisValueLabel || "";
        const total = params.reduce((sum, item) => sum + Number(item.data || 0), 0);
        const lines = [`<strong>${province}</strong>`, `2020年粮食生产碳排放：${formatValue(total, 2)} 万吨`];
        params.forEach((item) => {
          lines.push(`${item.marker}${item.seriesName}：${formatValue(item.data, 2)} 万吨`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 0,
      icon: "roundRect",
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 11 },
      data: (source.series || []).map((item) => item.name),
    },
    grid: { left: "22%", right: "8%", top: 58, bottom: 18, containLabel: true },
    xAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    yAxis: {
      type: "category",
      data: source.provinces || [],
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.72)", fontSize: 11 },
    },
    series: (source.series || []).map((item, index) => ({
      name: item.name,
      type: "bar",
      stack: "total",
      barMaxWidth: 14,
      itemStyle: { color: colors[index % colors.length] },
      data: item.values || [],
    })),
  });
  bindResize(chart);
}

function initRankingChart(payload) {
  const chart = useChart("echart6");
  if (!chart) return;
  const ranking = payload.charts?.provinceRanking2020 || [];
  const sorted = [...ranking].sort((a, b) => a.value - b.value);
  const topHighlightStart = Math.max(0, sorted.length - 3);
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const item = sorted[params?.[0]?.dataIndex || 0];
        return `<strong>${item?.name || ""}</strong><br/>2020年粮食生产碳排放：${formatValue(item?.value, 2)} 万吨`;
      },
    },
    grid: { left: "18%", right: "14%", top: 28, bottom: 14, containLabel: true },
    xAxis: {
      type: "value",
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)", fontSize: 11 },
    },
    yAxis: {
      type: "category",
      data: sorted.map((item) => item.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.72)", fontSize: 11 },
    },
    series: [
      {
        type: "bar",
        data: sorted.map((item, index) => ({
          value: item.value,
          itemStyle:
            index >= topHighlightStart
              ? {
                  borderRadius: [0, 6, 6, 0],
                  color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                    { offset: 0, color: "#ffe27a" },
                    { offset: 1, color: "#ff9f43" },
                  ]),
                }
              : undefined,
        })),
        barMaxWidth: 14,
        itemStyle: {
          borderRadius: [0, 6, 6, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: "#7dffb6" },
            { offset: 1, color: "#0ac29a" },
          ]),
        },
        label: { show: false },
      },
    ],
  });
  bindResize(chart);
}

function initMapChart(payload) {
  const chart1997 = useChart("map_1997");
  const chart2020 = useChart("map_2020");
  if (!chart1997 || !chart2020) return;
  const mapInfo = payload.charts?.provinceMap || {};
  const yearKeys = (payload.mapYears || [1997, 2020]).map(String);
  const sharedMax = Math.max(
    ...yearKeys.flatMap((year) => (mapInfo.valuesByYear?.[year] || []).map((item) => item.value)),
    1
  );

  function buildOption(year) {
    const mapData = mapInfo.valuesByYear?.[year] || [];
    const rankedData = [...mapData].sort((a, b) => b.value - a.value);
    const topSpots = rankedData
      .slice(0, 4)
      .map((item) => ({
        name: item.name,
        value: (PROVINCE_CENTER[item.name] || []).concat(item.value),
      }))
      .filter((item) => item.value.length === 3);
    return {
      tooltip: {
        trigger: "item",
        confine: true,
        position: tooltipPosition,
        extraCssText: "max-width: 220px; white-space: normal; line-height: 1.6;",
        formatter(params) {
          const value = Array.isArray(params.value) ? params.value[2] : params.value;
          const rank = rankedData.findIndex((item) => item.name === params.name);
          return [
            `<strong>${params.name}</strong>`,
            `${year}年粮食生产碳排放：${formatValue(value, 2)} 万吨`,
            rank >= 0 ? `省级排序：第 ${rank + 1} 位` : "",
          ]
            .filter(Boolean)
            .join("<br/>");
        },
      },
      visualMap: {
        min: 0,
        max: sharedMax,
        calculable: false,
        show: false,
        inRange: { color: ["#123f7a", "#1da2ff", "#9ce5ff"] },
      },
      geo: {
        map: "china",
        roam: false,
        zoom: 1.02,
        label: { show: false },
        itemStyle: {
          areaColor: "#173866",
          borderColor: "#6ad8ff",
          borderWidth: 1,
          shadowColor: "rgba(36,126,255,.18)",
          shadowBlur: 8,
        },
        emphasis: {
          label: { show: false },
          itemStyle: { areaColor: "#38a9ff" },
        },
      },
      series: [
        {
          name: `全国粮食生产碳排放 ${year}`,
          type: "map",
          geoIndex: 0,
          data: mapData,
        },
        {
          name: `高排放省份 ${year}`,
          type: "effectScatter",
          coordinateSystem: "geo",
          data: topSpots,
          symbolSize(val) {
            return Math.max(7, Math.min(15, val[2] / 360));
          },
          rippleEffect: { scale: 3, brushType: "stroke" },
          itemStyle: { color: "#ffe36c", shadowBlur: 10, shadowColor: "rgba(255,227,108,.45)" },
          label: { show: false },
        },
      ],
    };
  }

  chart1997.setOption(buildOption("1997"));
  chart2020.setOption(buildOption("2020"));
  bindResize(chart1997);
  bindResize(chart2020);
  bindAutoTooltip(chart1997, 0, (mapInfo.valuesByYear?.["1997"] || []).length);
  bindAutoTooltip(chart2020, 0, (mapInfo.valuesByYear?.["2020"] || []).length);
}

export function initCarbonMapCharts() {
  const payload = getPayload();
  if (!document.getElementById("echart1")) return;
  initTrendChart(payload);
  initInputOutputChart(payload);
  initFarmGateDonuts(payload);
  initEfficiencyChart(payload);
  initSourceChart(payload);
  initRankingChart(payload);
  initMapChart(payload);
}
