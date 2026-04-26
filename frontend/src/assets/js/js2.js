import * as echarts from "echarts";
import "@/assets/chinaMap/js/china.js";

const SOUTHWEST = ["重庆", "四川", "贵州", "云南"];
const PROVINCE_CENTER = {
  重庆: [106.54, 29.59],
  四川: [104.06, 30.67],
  贵州: [106.71, 26.57],
  云南: [102.73, 25.04],
};

function getPayload() {
  if (typeof window === "undefined") return {};
  return window.__PORTAL_CARBON_SINK__ || {};
}

function getState() {
  return getPayload().state || {};
}

function useChart(id) {
  const el = document.getElementById(id);
  if (!el) return null;
  return echarts.getInstanceByDom(el) || echarts.init(el);
}

function bindResize(chart) {
  if (!chart || chart.__sinkResizeBound) return;
  const handler = () => chart.resize();
  window.addEventListener("resize", handler);
  chart.__sinkResizeBound = handler;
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

function cropShort(name) {
  return name.replace("产量 (万吨)", "").replace("播种面积 (千公顷)", "");
}

function getYearValue(group, yearKey, region, indicator) {
  return group?.valuesByYear?.[String(yearKey)]?.[region]?.[indicator] ?? 0;
}

function formatValue(value, digits = 1) {
  const number = Number(value || 0);
  return Number.isFinite(number) ? number.toFixed(digits) : "0.0";
}

function bindAutoTooltip(chart, seriesIndex, dataLength, delay = 2400, showTip = false) {
  if (!chart || !dataLength) return;
  if (chart.__sinkTipTimer) clearInterval(chart.__sinkTipTimer);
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
  chart.__sinkTipTimer = setInterval(tick, delay);
}

function initEmissionChart(payload) {
  const chart = useChart("sinkEmissionChart");
  if (!chart) return;
  const baseYear = String(payload.emissionYears?.[0] || 1997);
  const latestYear = String(payload.emissionYears?.[payload.emissionYears.length - 1] || 2020);
  const baseData = payload.charts?.emissionComparison?.valuesByYear?.[baseYear] || [];
  const latestData = payload.charts?.emissionComparison?.valuesByYear?.[latestYear] || [];
  const regions = latestData.map((item) => item.name);
  const baseMap = Object.fromEntries(baseData.map((item) => [item.name, item.value]));
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const region = params?.[0]?.axisValueLabel || "";
        const base = params?.[0]?.data ?? 0;
        const latest = params?.[1]?.data ?? 0;
        const delta = latest - base;
        return [
          `<strong>${region}</strong>`,
          `${baseYear}年：${formatValue(base, 2)} 万吨`,
          `${latestYear}年：${formatValue(latest, 2)} 万吨`,
          `变化：${delta >= 0 ? "+" : ""}${formatValue(delta, 2)} 万吨`,
        ].join("<br/>");
      },
    },
    legend: {
      top: 8,
      right: 0,
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 10 },
      data: [baseYear, latestYear],
    },
    grid: { left: "9%", right: "8%", top: 54, bottom: 18, containLabel: true },
    xAxis: {
      type: "category",
      data: regions,
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.7)" },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: [
      {
        name: baseYear,
        type: "bar",
        data: regions.map((name) => baseMap[name] || 0),
        barMaxWidth: 16,
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: "rgba(93, 164, 255, 0.75)",
        },
      },
      {
        name: latestYear,
        type: "bar",
        data: latestData.map((item) => item.value),
        barMaxWidth: 16,
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#6ae6ff" },
            { offset: 1, color: "#1f81ff" },
          ]),
        },
        label: {
          show: true,
          position: "top",
          color: "rgba(255,255,255,.85)",
          fontSize: 10,
          formatter(value) {
            return formatValue(value.data, 1);
          },
        },
      },
    ],
  });
  bindResize(chart);
  bindAutoTooltip(chart, 1, regions.length);
}

function initCropYieldChart(payload) {
  const chart = useChart("sinkCropChart");
  if (!chart) return;
  const selectedYear = String(getState().selectedCropYear || payload.cropYears?.[payload.cropYears.length - 1] || 2024);
  const group = payload.charts?.cropYield || {};
  const indicators = group.indicators || [];
  const regions = group.regions || SOUTHWEST;
  const colors = ["#58d5ff", "#7dffb6", "#ffc86b", "#9e85ff"];
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const crop = params?.[0]?.axisValueLabel || "";
        const lines = [`<strong>${selectedYear}年 ${crop}</strong>`];
        params.forEach((item) => {
          lines.push(`${item.marker}${item.seriesName}：${formatValue(item.data, 2)} 万吨`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 8,
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 10 },
      data: regions,
    },
    grid: { left: "20%", right: "6%", top: 52, bottom: 18, containLabel: true },
    xAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    yAxis: {
      type: "category",
      data: indicators.map(cropShort),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.72)", fontSize: 11 },
    },
    series: regions.map((region, index) => ({
      name: region,
      type: "bar",
      barMaxWidth: 12,
      itemStyle: { color: colors[index % colors.length] },
      data: indicators.map((indicator) => getYearValue(group, selectedYear, region, indicator)),
    })),
  });
  bindResize(chart);
}

function initAreaChart(payload) {
  const chart = useChart("sinkAreaChart");
  if (!chart) return;
  const selectedYear = String(getState().selectedAreaYear || payload.areaYears?.[payload.areaYears.length - 1] || 2023);
  const group = payload.charts?.sowingArea || {};
  const indicators = group.indicators || [];
  const regions = group.regions || SOUTHWEST;
  const colors = ["#00d8a8", "#43b8ff", "#ffd36a", "#8f75ff"];
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const crop = params?.[0]?.axisValueLabel || "";
        const lines = [`<strong>${selectedYear}年 ${crop}</strong>`];
        params.forEach((item) => {
          lines.push(`${item.marker}${item.seriesName}：${formatValue(item.data, 2)} 千公顷`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 8,
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 10 },
      data: regions,
    },
    grid: { left: "8%", right: "7%", top: 54, bottom: 32, containLabel: true },
    xAxis: {
      type: "category",
      data: indicators.map(cropShort),
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.68)", interval: 0, rotate: 20, fontSize: 10 },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: regions.map((region, index) => ({
      name: region,
      type: "bar",
      stack: "area",
      barMaxWidth: 16,
      itemStyle: { color: colors[index % colors.length] },
      data: indicators.map((indicator) => getYearValue(group, selectedYear, region, indicator)),
    })),
  });
  bindResize(chart);
}

function initStructureChart(payload) {
  const chart = useChart("sinkStructureChart");
  if (!chart) return;
  const years = (payload.emissionYears || [1997, 2020]).map(String);
  const structureByYear = payload.charts?.emissionStructure?.valuesByYear || {};
  const sources = ["农资投入", "土地利用", "秸秆焚烧", "水稻生长过程"];
  const colors = ["#43c7ff", "#65e6a3", "#ffc96b", "#ff8c8c"];
  const categories = SOUTHWEST.flatMap((region) => years.map((year) => `${region}\n${year}`));
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const label = params?.[0]?.axisValueLabel || "";
        const lines = [`<strong>${label.replace("\n", " ")}</strong>`];
        params.forEach((item) => {
          lines.push(`${item.marker}${item.seriesName}：${formatValue(item.data, 2)} 万吨`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 8,
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 10 },
      data: sources,
    },
    grid: { left: "14%", right: "7%", top: 54, bottom: 18, containLabel: true },
    xAxis: {
      type: "category",
      data: categories,
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.68)", fontSize: 10, interval: 0 },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: sources.map((source, index) => ({
      name: source,
      type: "bar",
      stack: "source",
      barMaxWidth: 12,
      itemStyle: { color: colors[index % colors.length] },
      data: SOUTHWEST.flatMap((region) =>
        years.map((year) => structureByYear?.[year]?.[region]?.[source] || 0)
      ),
    })),
  });
  bindResize(chart);
}

function initEfficiencyChart(payload) {
  const chart = useChart("sinkEfficiencyChart");
  if (!chart) return;
  const selectedYear = String(getState().selectedEfficiencyYear || payload.efficiencyYears?.[payload.efficiencyYears.length - 1] || 2024);
  const points = payload.charts?.efficiencyScatter?.pointsByYear?.[selectedYear] || [];
  const colors = {
    重庆: "#58d5ff",
    四川: "#7dffb6",
    贵州: "#ffd36a",
    云南: "#9e85ff",
  };
  chart.setOption({
    tooltip: {
      confine: true,
      position: tooltipPosition,
      extraCssText: "max-width: 220px; white-space: normal; line-height: 1.6;",
      formatter(params) {
        const point = points[params.dataIndex] || {};
        return [
          `<strong>${point.region || ""}</strong>`,
          `${selectedYear}年农业产值：${formatValue(point.output, 2)} 亿元`,
          `${selectedYear}年化肥投入：${formatValue(point.fertilizer, 2)} 万吨`,
          `单位产值化肥投入：${formatValue(point.ratio, 4)} 万吨/亿元`,
        ].join("<br/>");
      },
    },
    grid: { left: "10%", right: "8%", top: 24, bottom: 30, containLabel: true },
    xAxis: {
      type: "value",
      name: "农业产值（亿元）",
      nameTextStyle: { color: "rgba(255,255,255,.54)" },
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    yAxis: {
      type: "value",
      name: "单位产值化肥投入",
      nameTextStyle: { color: "rgba(255,255,255,.54)" },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: [
      {
        type: "scatter",
        data: points.map((item) => [item.output, item.ratio, item.fertilizer]),
        symbolSize(value) {
          return Math.max(18, value[2] / 6);
        },
        label: {
          show: true,
          position: "top",
          formatter(params) {
            return points[params.dataIndex]?.region || "";
          },
          color: "#fff",
          backgroundColor: "rgba(5,20,35,0.58)",
          borderRadius: 10,
          padding: [2, 6],
        },
        itemStyle: {
          color(params) {
            return colors[points[params.dataIndex]?.region] || "#58d5ff";
          },
          shadowBlur: 14,
          shadowColor: "rgba(88,213,255,.35)",
        },
      },
    ],
  });
  bindResize(chart);
}

function initLivestockChart(payload) {
  const chart = useChart("sinkLivestockChart");
  if (!chart) return;
  const selectedYear = String(getState().selectedLivestockYear || payload.livestockYears?.[payload.livestockYears.length - 1] || 2024);
  const group = payload.charts?.livestock || {};
  const indicators = group.indicators || [];
  const regions = group.regions || SOUTHWEST;
  const colors = ["#4dd8ff", "#7dffb6", "#ffd36a", "#9b7dff"];
  chart.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter(params) {
        const item = params?.[0]?.axisValueLabel || "";
        const lines = [`<strong>${selectedYear}年 ${item}</strong>`];
        params.forEach((seriesItem) => {
          lines.push(`${seriesItem.marker}${seriesItem.seriesName}：${formatValue(seriesItem.data, 2)}`);
        });
        return lines.join("<br/>");
      },
    },
    legend: {
      top: 8,
      textStyle: { color: "rgba(255,255,255,.72)", fontSize: 10 },
      data: regions,
    },
    grid: { left: "8%", right: "7%", top: 54, bottom: 24, containLabel: true },
    xAxis: {
      type: "category",
      data: indicators.map(cropShort),
      axisLine: { lineStyle: { color: "rgba(255,255,255,.16)" } },
      axisTick: { show: false },
      axisLabel: { color: "rgba(255,255,255,.68)", interval: 0, fontSize: 10 },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: "rgba(255,255,255,.08)" } },
      axisLabel: { color: "rgba(255,255,255,.62)" },
    },
    series: regions.map((region, index) => ({
      name: region,
      type: "bar",
      barMaxWidth: 12,
      itemStyle: { color: colors[index % colors.length] },
      data: indicators.map((indicator) => getYearValue(group, selectedYear, region, indicator)),
    })),
  });
  bindResize(chart);
}

function initSouthwestMap(payload) {
  const chart1997 = useChart("southwestMap1997");
  const chart2020 = useChart("southwestMap2020");
  if (!chart1997 || !chart2020) return;
  const years = (payload.emissionYears || [1997, 2020]).map(String);
  const valuesByYear = payload.charts?.emissionComparison?.valuesByYear || {};
  const sharedMax = Math.max(
    ...years.flatMap((year) => (valuesByYear?.[year] || []).map((item) => item.value)),
    1
  );

  function buildOption(selectedYear) {
    const comparison = valuesByYear?.[selectedYear] || [];
    const dataByName = {};
    comparison.forEach((item) => {
      dataByName[item.name] = item.value;
    });
    const mapData = SOUTHWEST.map((name) => ({ name, value: dataByName[name] || 0 }));
    const ranked = [...mapData].sort((a, b) => b.value - a.value);
    const scatter = SOUTHWEST.map((name) => ({
      name,
      value: (PROVINCE_CENTER[name] || []).concat(dataByName[name] || 0),
    }));
    return {
      tooltip: {
        confine: true,
        position: tooltipPosition,
        extraCssText: "max-width: 220px; white-space: normal; line-height: 1.6;",
        formatter(params) {
          const value = Array.isArray(params.value) ? params.value[2] : params.value;
          const rank = ranked.findIndex((item) => item.name === params.name);
          return [
            `<strong>${params.name}</strong>`,
            `${selectedYear}年粮食生产碳排放：${formatValue(value, 2)} 万吨`,
            rank >= 0 ? `西南区域排序：第 ${rank + 1} 位` : "",
          ]
            .filter(Boolean)
            .join("<br/>");
        },
      },
      visualMap: {
        min: 0,
        max: sharedMax,
        show: false,
        inRange: { color: ["#21426d", "#1ea6ff", "#ffd56a"] },
      },
      geo: {
        map: "china",
        roam: false,
        center: [103.6, 28.5],
        zoom: 2.12,
        label: { show: false },
        itemStyle: {
          areaColor: "rgba(14,30,55,0.02)",
          borderColor: "rgba(141,198,255,.06)",
          borderWidth: 0.5,
        },
        emphasis: { itemStyle: { areaColor: "#22538a" } },
        regions: SOUTHWEST.map((name) => ({
          name,
          itemStyle: {
            areaColor: "#1f8fff",
            borderColor: "#9fe2ff",
            borderWidth: 1.3,
            shadowBlur: 18,
            shadowColor: "rgba(31,143,255,.35)",
          },
          label: { show: false },
        })),
      },
      series: [
        {
          name: `西南地区粮食生产碳排放 ${selectedYear}`,
          type: "map",
          geoIndex: 0,
          data: mapData,
        },
        {
          name: `西南省市 ${selectedYear}`,
          type: "effectScatter",
          coordinateSystem: "geo",
          data: scatter,
          symbolSize(val) {
            return Math.max(9, val[2] / 170);
          },
          rippleEffect: { scale: 3, brushType: "stroke" },
          itemStyle: { color: "#ffe36c", shadowBlur: 14, shadowColor: "rgba(255,227,108,.45)" },
          label: { show: false },
        },
      ],
    };
  }

  chart1997.setOption(buildOption(years[0]));
  chart2020.setOption(buildOption(years[1] || years[0]));
  bindResize(chart1997);
  bindResize(chart2020);
  bindAutoTooltip(chart1997, 0, SOUTHWEST.length);
  bindAutoTooltip(chart2020, 0, SOUTHWEST.length);
}

export function initCarbonSinkCharts() {
  const payload = getPayload();
  if (!document.getElementById("sinkEmissionChart")) return;
  initEmissionChart(payload);
  initCropYieldChart(payload);
  initAreaChart(payload);
  initStructureChart(payload);
  initEfficiencyChart(payload);
  initLivestockChart(payload);
  initSouthwestMap(payload);
}
