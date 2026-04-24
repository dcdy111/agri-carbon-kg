<template>
  <div class="calculate-page">

    <!-- ========= 公式说明卡片 ========= -->
    <el-card class="formula-card">
      <div class="formula-title">农田碳效计算公式说明</div>

      <div class="formula-box">
        <p><b>碳排放大于碳吸收的系统为碳源，反之为碳汇。</b></p>

        <p>
          <b>碳排放（系数法，李波等 2011 六源）：</b>
          Et = Gf·δ<sub>f</sub> + Gp·δ<sub>p</sub> + Ge·δ<sub>e</sub> + Gs·δ<sub>s</sub> + Am·δ<sub>m</sub> + Gi·δ<sub>i</sub>
          （单位：kg C）
        </p>

        <p><b>参数说明：</b></p>
        <p>
          Gf：化肥(kg)；Gp：农药(kg)；Ge：农膜(kg)；Gs：农用柴油(kg)；
          Am：农作物播种面积(hm²)；Gi：灌溉面积(hm²)。机械能耗以柴油为主纳入 Gs，不再单列机械动力。
        </p>

        <p>
          <b>排放系数 δ（kg C 与活动水平单位之比）：</b>
          δ<sub>f</sub>=0.8956，δ<sub>p</sub>=4.9341，δ<sub>e</sub>=5.18，δ<sub>s</sub>=0.5927，
          δ<sub>m</sub>=16.47，δ<sub>i</sub>=20.476（灌溉已按火电比例修正）。
        </p>

        <p>农作物大气固碳计算公式：Ct = Σ(Cf · Yw / Hi)</p>
        <p>Cf：碳吸收率；Yw：经济产量；Hi：经济系数</p>

        <p>净碳汇计算公式：Nt = Ct - Et</p>
        <p>Nt：净碳汇；Ct：碳吸收量；Et：碳排放量。</p>

        <p>
          碳排放强度、碳吸收强度及净碳汇强度 =
          碳排放量 / 耕地面积、碳吸收量 / 耕地面积、净碳汇量 / 耕地面积。
        </p>
      </div>

      <!-- ======= 经济系数表 ======= -->
      <div class="coeff-table-container">
        <h3>农作物碳吸收率与经济系数表</h3>
        <table class="coeff-table">
          <tbody>
            <tr>
              <th></th>
              <th>蔬菜</th>
              <th>水稻</th>
              <th>小麦</th>
              <th>玉米</th>
              <th>薯类</th>
              <th>大豆</th>
              <th>花生</th>
              <th>油菜</th>
            </tr>
            <tr>
              <th>经济系数</th>
              <td>0.600</td><td>0.450</td><td>0.400</td><td>0.400</td>
              <td>0.700</td><td>0.340</td><td>0.430</td><td>0.250</td>
            </tr>
            <tr>
              <th>碳吸收率</th>
              <td>0.450</td><td>0.414</td><td>0.485</td><td>0.471</td>
              <td>0.423</td><td>0.450</td><td>0.450</td><td>0.450</td>
            </tr>
          </tbody>
        </table>
      </div>
    </el-card>

    <!-- ========= 搜索 + 三按钮 ========= -->
    <div class="action-bar">
      <el-input
        v-model="input"
        placeholder="请输入农作物名称"
        class="search-box"
      >
        <el-button slot="append" class="btn-green-1" @click="mohuSearch">
          查询
        </el-button>
      </el-input>

      <div class="btn-area">
        <el-button class="btn-green-1" @click="dialogFormVisible1 = true">农作物碳汇计算</el-button>
        <el-button class="btn-green-2" @click="dialogFormVisible2 = true">畜禽养殖碳排放计算</el-button>
        <el-button class="btn-green-3" @click="dialogFormVisible3 = true">区域农田 CO₂ 排放预测</el-button>
      </div>
    </div>

    <!-- ========= 列表显示（已修复乱码）========= -->
    <el-card class="table-card">
      <el-table :data="listData" stripe border class="data-table">
        <el-table-column fixed label="#" width="70" prop="cropId" />
        <el-table-column label="农作物名" width="120" prop="cropName" />
        <el-table-column label="月份" width="100" prop="month" />
        <el-table-column label="碳排放强度(千克/公顷)" width="180" prop="emissionIntensity" />
        <el-table-column label="碳吸收强度(千克/公顷)" width="180" prop="absorptionIntensity" />
        <el-table-column label="净碳汇强度(千克/公顷)" width="180" prop="carbonSink" />

        <el-table-column fixed="right" label="操作" width="240">
          <template slot-scope="scope">
            <el-button size="mini" type="primary" @click="dialogFormVisible = true; handleEdit(scope.$index, scope.row)">
              新数据分析
            </el-button>
            <el-button size="mini" type="danger" plain @click="deletes(scope.row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-button size="mini" @click="upt">上一页</el-button>
        <el-button size="mini" @click="next">下一页</el-button>
      </div>
    </el-card>

    <!-- ================= 弹窗部分：原来的四个弹窗全加回来 ================= -->

    <!-- 更新碳汇数据 -->
    <el-dialog title="更新碳汇数据" :visible.sync="dialogFormVisible">
      <el-form :model="up" ref="up">
        <el-form-item label=" " :label-width="formLabelWidth">
          <el-input v-model="up.cropId" autocomplete="off" disabled />
        </el-form-item>
        <el-form-item label="农作物名称" :label-width="formLabelWidth">
          <el-input v-model="up.cropName" autocomplete="off" />
        </el-form-item>
        <el-form-item label="月份" :label-width="formLabelWidth">
          <el-input v-model="up.month" autocomplete="off" />
        </el-form-item>
        <el-form-item label="化肥使用量(千克)" :label-width="formLabelWidth">
          <el-input v-model="up.fertilizer" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农药使用量(千克)" :label-width="formLabelWidth">
          <el-input v-model="up.pesticide" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物播种面积(公顷)" :label-width="formLabelWidth">
          <el-input v-model="up.area" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农业灌溉面积(公顷)" :label-width="formLabelWidth">
          <el-input v-model="up.irrigate" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农膜使用量(千克)" :label-width="formLabelWidth">
          <el-input v-model="up.film" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农业机械总动力(千瓦)" :label-width="formLabelWidth">
          <el-input v-model="up.Wm" autocomplete="off" />
          <span class="field-hint">不参与本式加总，机械碳排放入柴油项</span>
        </el-form-item>
        <el-form-item label="农用柴油使用量(千克)" :label-width="formLabelWidth">
          <el-input v-model="up.Gs" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物经济系数" :label-width="formLabelWidth">
          <el-input v-model="up.coefficient" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物碳吸收率" :label-width="formLabelWidth">
          <el-input v-model="up.absorption" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物经济产量(千克)" :label-width="formLabelWidth">
          <el-input v-model="up.output" autocomplete="off" />
        </el-form-item>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button @click="dialogFormVisible = false">取 消</el-button>
        <el-button type="primary" @click="updates">提交</el-button>
      </div>
    </el-dialog>

    <!-- 农作物碳汇计算 -->
    <el-dialog title="输入计算参数" :visible.sync="dialogFormVisible1">
      <el-form :model="add" ref="add">
        <el-form-item label="农作物名称" :label-width="formLabelWidth">
          <el-input v-model="add.cropName" autocomplete="off" />
        </el-form-item>
        <el-form-item label="月份" :label-width="formLabelWidth">
          <el-input v-model="add.month" autocomplete="off" />
        </el-form-item>
        <el-form-item label="化肥使用量(kg)" :label-width="formLabelWidth">
          <el-input v-model="add.fertilizer" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农药使用量(kg)" :label-width="formLabelWidth">
          <el-input v-model="add.pesticide" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物播种面积(hm²)" :label-width="formLabelWidth">
          <el-input v-model="add.area" autocomplete="off" />
        </el-form-item>
        <el-form-item label="灌溉面积(hm²)" :label-width="formLabelWidth">
          <el-input v-model="add.irrigate" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农膜使用量(千克)" :label-width="formLabelWidth">
          <el-input v-model="add.film" autocomplete="off" />
        </el-form-item>
        <el-form-item label="机械总动力(kW)" :label-width="formLabelWidth">
          <el-input v-model="add.Wm" autocomplete="off" />
          <span class="field-hint">不参与本式加总</span>
        </el-form-item>
        <el-form-item label="农用柴油使用量(千克)" :label-width="formLabelWidth">
          <el-input v-model="add.Gs" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物经济系数" :label-width="formLabelWidth">
          <el-input v-model="add.coefficient" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物碳吸收率" :label-width="formLabelWidth">
          <el-input v-model="add.absorption" autocomplete="off" />
        </el-form-item>
        <el-form-item label="农作物经济产量(kg)" :label-width="formLabelWidth">
          <el-input v-model="add.output" autocomplete="off" />
        </el-form-item>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button @click="dialogFormVisible1 = false">取 消</el-button>
        <el-button type="primary" @click="submitf">提交</el-button>
      </div>
    </el-dialog>

    <!-- 畜禽养殖碳排放计算 -->
    <el-dialog title="畜禽养殖碳排放计算" :visible.sync="dialogFormVisible2" width="50%">
      <el-form :model="livestock" label-width="150px" ref="livestock">
        <el-form-item label="养殖用地面积(公顷)">
          <el-input v-model="livestock.area" type="number" placeholder="请输入养殖用地面积" />
        </el-form-item>
        <el-form-item label="猪的数量(头)">
          <el-input v-model="livestock.pig" type="number" placeholder="请输入猪的养殖数量" />
        </el-form-item>
        <el-form-item label="牛的数量(头)">
          <el-input v-model="livestock.cattle" type="number" placeholder="请输入牛的养殖数量" />
        </el-form-item>
        <el-form-item label="羊的数量(头)">
          <el-input v-model="livestock.sheep" type="number" placeholder="请输入羊的养殖数量" />
        </el-form-item>
        <el-form-item label="驴的数量(头)">
          <el-input v-model="livestock.donkey" type="number" placeholder="请输入驴的养殖数量" />
        </el-form-item>
        <el-form-item label="家禽的数量(只)">
          <el-input v-model="livestock.poultry" type="number" placeholder="请输入家禽的养殖数量" />
        </el-form-item>
        <el-divider></el-divider>
        <el-form-item label="总碳排放量">
          <el-tag size="large" type="danger">
            {{ livestockResult.totalEmissions.toFixed(3) }} tC/年
          </el-tag>
        </el-form-item>
        <el-form-item label="碳排放因子" v-if="livestock.area > 0">
          <el-tag size="large" type="warning">
            {{ livestockResult.emissionFactor.toFixed(3) }} tC/公顷/年
          </el-tag>
        </el-form-item>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button @click="dialogFormVisible2 = false">取 消</el-button>
        <el-button type="primary" @click="calculateLivestock">计 算</el-button>
        <el-button type="success" @click="resetLivestock">重 置</el-button>
      </div>
    </el-dialog>

    <!-- 区域农田 CO2 排放预测 -->
    <el-dialog title="区域农田CO2排放量预测" :visible.sync="dialogFormVisible3" width="60%">
      <el-form :model="regionPrediction" label-width="180px" ref="regionPrediction">
        <el-form-item label="预测方法">
          <el-radio-group v-model="regionPrediction.predictionMethod">
            <el-radio label="empirical">经验线性（兼容旧版）</el-radio>
            <el-radio label="ml">CatBoost 机器学习</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="省">
          <el-input v-model="regionPrediction.province" placeholder="请输入省份，如：河南省" />
        </el-form-item>
        <el-form-item label="市">
          <el-input v-model="regionPrediction.city" placeholder="请输入城市，如：郑州市" />
        </el-form-item>
        <el-form-item label="县">
          <el-input v-model="regionPrediction.county" placeholder="请输入县/区，如：登封市" />
        </el-form-item>

        <el-divider>播种面积数据（千公顷）</el-divider>
        <el-form-item label="农田农作物总播种面积">
          <el-input v-model="regionPrediction.totalArea" type="number" placeholder="单位：千公顷" />
        </el-form-item>
        <el-form-item label="小麦播种面积">
          <el-input v-model="regionPrediction.wheatArea" type="number" placeholder="单位：千公顷" />
        </el-form-item>
        <el-form-item label="玉米播种面积">
          <el-input v-model="regionPrediction.cornArea" type="number" placeholder="单位：千公顷" />
        </el-form-item>
        <el-form-item label="稻谷播种面积">
          <el-input v-model="regionPrediction.riceArea" type="number" placeholder="单位：千公顷" />
        </el-form-item>
        <el-form-item label="大豆播种面积">
          <el-input v-model="regionPrediction.soybeanArea" type="number" placeholder="单位：千公顷" />
        </el-form-item>

        <el-divider>产量数据（万吨）</el-divider>
        <el-form-item label="小麦产量">
          <el-input v-model="regionPrediction.wheatYield" type="number" placeholder="单位：万吨" />
        </el-form-item>
        <el-form-item label="玉米产量">
          <el-input v-model="regionPrediction.cornYield" type="number" placeholder="单位：万吨" />
        </el-form-item>
        <el-form-item label="大豆产量">
          <el-input v-model="regionPrediction.soybeanYield" type="number" placeholder="单位：万吨" />
        </el-form-item>
        <el-form-item label="稻谷产量">
          <el-input v-model="regionPrediction.riceYield" type="number" placeholder="单位：万吨" />
        </el-form-item>

        <el-divider v-if="co2PredictionResult.emission > 0"></el-divider>
        <el-form-item label="预测CO2排放量" v-if="co2PredictionResult.emission > 0">
          <el-tag size="large" type="danger">
            {{ co2PredictionResult.emission.toFixed(2) }} {{ co2PredictionResult.unit }}
          </el-tag>
        </el-form-item>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button @click="dialogFormVisible3 = false">取 消</el-button>
        <el-button type="primary" @click="predictCO2Emission" :loading="co2PredictionResult.loading">
          {{ co2PredictionResult.loading ? '预测中...' : '开始预测' }}
        </el-button>
        <el-button type="success" @click="resetRegionPrediction">重 置</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import axios from 'axios';
import { API_BASE, API_PATHS } from '@/config/api.js';

import "@/assets/css/login.css";
import "@/assets/css/goods.css";
export default {
  name: "calculatePages",
  data() {
                return {
                    info:[],
                    add:{
                        cropName:'小麦',
                        month:'3月份' ,
                        fertilizer:'',
                        pesticide:'',
                        area:'',
                        irrigate:'',
                        film:'',
                        Wm:'',
                        Gs:'',
                        coefficient:'0.400',
                        absorption:'0.485',
                        output:'',
                    },
                    up:{
                        cropName:'小麦',
                        month:'4月份' ,
                        fertilizer:'',
                        pesticide:'',
                        area:'',
                        irrigate:'',
                        film:'',
                        Wm:'',
                        Gs:'',
                        coefficient:'0.400',
                        absorption:'0.485',
                        output:'',
                    },
                    listData:[],
                    calData:{
                        cropName:'',
                        month:'' ,
                        emissionIntensity:0,
                        absorptionIntensity:0,
                        carbonSink:0
                    },
                    emiAdd:0,
                    absAdd:0,
                    carAdd:0,
                    updata:'',
                    input:'',
                    cropId:'',
                    tableData:{},
                    dialogFormTitle: "",
                    dialogFormVisible: false,
                    dialogFormVisible1: false,
                    dialogFormVisible2: false,
                    dialogFormVisible3: false,
                    formLabelWidth: '120px',
                    // 畜禽养殖数据
                    livestock: {
                        area: 0,
                        pig: 0,
                        cattle: 0,
                        sheep: 0,
                        donkey: 0,
                        poultry: 0
                    },
                    // 区域农田CO2预测数据
                    regionPrediction: {
                        predictionMethod: 'empirical',
                        province: '',
                        city: '',
                        county: '',
                        totalArea: 0,
                        wheatArea: 0,
                        cornArea: 0,
                        riceArea: 0,
                        soybeanArea: 0,
                        wheatYield: 0,
                        cornYield: 0,
                        soybeanYield: 0,
                        riceYield: 0
                    },
                    // CO2预测结果
                    co2PredictionResult: {
                        emission: 0,
                        unit: '',
                        loading: false
                    },
                    // 畜禽碳排放系数 (tC/头/年 or tC/只/年)
                    livestockCoefficients: {
                        pig: 0.082,      // 猪
                        cattle: 0.796,   // 牛
                        sheep: 0.075,    // 羊
                        donkey: 0.037,   // 驴
                        poultry: 0.00395 // 家禽
                    },
                    // 畜禽计算结果
                    livestockResult: {
                        totalEmissions: 0,
                        emissionFactor: 0
                    },
                    tableDatas: {
                        // listdata:[],
                        formdata:{},
                        num:0,
                        total:'',
                        size:6,
                        page:0
                    },
                    result:{
                        cropName:'',
                        month:'' ,
                        emissionIntensity:0,
                        absorptionIntensity:0,
                        carbonSink:0
                    },
                }
            },
            created(){
                this.getAll();  // 页面加载时自动获取碳汇数据
            },
            methods: {
                /** 种植业碳排放 Et（kg C）：后端李波(2011) 六源系数法 */
                async fetchPlantingEtKgCFromApi (row) {
                    const body = {
                        fertilizerKg: Number(row.fertilizer) || 0,
                        pesticideKg: Number(row.pesticide) || 0,
                        filmKg: Number(row.film) || 0,
                        dieselKg: Number(row.Gs) || 0,
                        sowingAreaHa: Number(row.area) || 0,
                        irrigationAreaHa: Number(row.irrigate) || 0
                    };
                    const res = await axios.post(
                        `${API_BASE}${API_PATHS.OPERATOR_PLANTING_COEFFICIENT}`,
                        body
                    );
                    const d = res.data;
                    if (!d || d.success === false) {
                        throw new Error((d && d.message) || '系数法计算失败');
                    }
                    return Number(d.emissionKgC);
                },
                resetForm(formName){
                    // 添加安全检查，避免ref不存在时报错
                    if (this.$refs[formName]) {
                        this.$refs[formName].resetFields();
                    }
                },
                getAll(){
                this.tableDatas.page =(this.tableDatas.num)*(this.tableDatas.size),
                    console.log(this.tableDatas.num);
                axios.get(`${API_BASE}${API_PATHS.CROP_PAGES}?num=${this.tableDatas.page}&size=${this.tableDatas.size}`)
                    .then(res=>{
                    console.log(res.data.records);
                    this.listData=res.data.records;
                    this.tableDatas.total=res.data.total;
                    }).catch(err => {
                        console.error(err);
                        alert('加载列表失败：' + (err.response?.data?.message || err.message || '网络错误'));
                    });
                },
                next(){
                    if(this.tableDatas.num<this.tableDatas.total-1){
                        this.tableDatas.num++;
                    }else
                        alert("已经是最后一页了")
                    this.getAll();
                },
                upt(){
                    if(this.tableDatas.page>0){
                        this.tableDatas.num--;
                    }else{
                        alert("已经是第一页了")
                    }
                    this.getAll();
                },
                handleEdit(index, row) {
                    axios.get(`${API_BASE}${API_PATHS.CROP_SELECT_ID}?id=${row.cropId}`).then(rel => {
                        this.up = rel.data || {};
                    }).catch(err => {
                        console.error(err);
                        alert('加载记录失败：' + (err.response?.data?.message || err.message || '网络错误'));
                    });
                },
                async submitf() {
                    this.result.cropName=this.add.cropName;
                    this.result.month=this.add.month;
                    const coef = parseFloat(this.add.coefficient);
                    if (!coef) {
                        alert('农作物经济系数不能为 0');
                        return;
                    }
                    try {
                        this.result.emissionIntensity = await this.fetchPlantingEtKgCFromApi(this.add);
                    } catch (e) {
                        console.error(e);
                        alert('碳排放（系数法）计算失败：' + (e.message || '网络错误'));
                        return;
                    }
                    this.result.absorptionIntensity=Number(this.add.output)*Number(this.add.absorption)/coef;
                    this.result.carbonSink=this.result.absorptionIntensity-this.result.emissionIntensity;
                    if (!Number.isFinite(this.result.emissionIntensity) || !Number.isFinite(this.result.absorptionIntensity) || !Number.isFinite(this.result.carbonSink)) {
                        alert('计算结果无效，请检查化肥、面积、产量等是否为有效数字');
                        return;
                    }
                    console.log(this.add);
                    console.log(this.result);
                    axios.post(`${API_BASE}${API_PATHS.CROP_SAVE}`, this.result).then(rel => {
                        const data = rel.data;
                        if (data && data.ok === false) {
                            alert(data.message || '保存失败');
                            return;
                        }
                        alert('Et(kg C)=' + this.result.emissionIntensity + '；Ct=' + this.result.absorptionIntensity + '；净碳汇=' + this.result.carbonSink + '（Et 由后端李波2011六源接口计算）');
                        this.dialogFormVisible1=false;
                        this.getAll();
                        this.resetForm('result');
                        this.resetForm('add');
                    }).catch(err => {
                        console.error(err);
                        alert('保存失败：' + (err.response?.data?.message || err.message || '网络错误'));
                    });
                },
                async updates() {
                    const coefUp = parseFloat(this.up.coefficient);
                    if (!coefUp) {
                        alert('农作物经济系数不能为 0');
                        return;
                    }
                    this.result.cropName=this.up.cropName;
                    this.result.month=this.up.month;
                    try {
                        this.result.emissionIntensity = await this.fetchPlantingEtKgCFromApi(this.up);
                    } catch (e) {
                        console.error(e);
                        alert('碳排放（系数法）计算失败：' + (e.message || '网络错误'));
                        return;
                    }
                    this.result.absorptionIntensity=Number(this.up.output)*Number(this.up.absorption)/coefUp;
                    this.result.carbonSink=this.result.absorptionIntensity-this.result.emissionIntensity;
                    if (!Number.isFinite(this.result.emissionIntensity) || !Number.isFinite(this.result.absorptionIntensity) || !Number.isFinite(this.result.carbonSink)) {
                        alert('计算结果无效，请检查输入是否为有效数字');
                        return;
                    }
                    console.log(this.up);
                    console.log(this.result);
                    try {
                        const rel = await axios.get(`${API_BASE}${API_PATHS.CROP_SELECT_ID}?id=${this.up.cropId}`);
                        this.calData = rel.data || {};
                        this.emiAdd=this.result.emissionIntensity-this.calData.emissionIntensity;
                        this.absAdd=this.result.absorptionIntensity-this.calData.absorptionIntensity;
                        this.carAdd=this.result.carbonSink-this.calData.carbonSink;
                        const payload = {
                            cropId: Number(this.up.cropId),
                            cropName: this.up.cropName,
                            month: this.up.month,
                            fertilizer: Number(this.up.fertilizer) || 0,
                            pesticide: Number(this.up.pesticide) || 0,
                            area: Number(this.up.area) || 0,
                            irrigate: Number(this.up.irrigate) || 0,
                            film: Number(this.up.film) || 0,
                            Wm: Number(this.up.Wm) || 0,
                            Gs: Number(this.up.Gs) || 0,
                            coefficient: Number(this.up.coefficient) || 0,
                            absorption: Number(this.up.absorption) || 0,
                            output: Number(this.up.output) || 0,
                            emissionIntensity: this.result.emissionIntensity,
                            absorptionIntensity: this.result.absorptionIntensity,
                            carbonSink: this.result.carbonSink
                        };
                        const putRes = await axios.put(`${API_BASE}${API_PATHS.CROP_ITEM}/${this.up.cropId}`, payload);
                        const pr = putRes.data;
                        if (pr && pr.ok === false) {
                            alert(pr.message || '更新失败');
                            return;
                        }
                        alert(this.calData.cropName+"农田生态系统"+this.up.month+"的碳排放比"+this.calData.month+"增加了"+this.emiAdd+"t，"+
                            "碳吸收增加了"+this.absAdd+"t，"+"碳汇增加了"+this.carAdd+"t，");
                        this.dialogFormVisible=false;
                        this.getAll();
                        this.resetForm('result');
                        this.resetForm('up');
                    } catch (err) {
                        console.error(err);
                        alert('更新失败：' + (err.response?.data?.message || err.message || '网络错误'));
                    }
                },
                deletes(row){
                    axios.delete(`${API_BASE}${API_PATHS.CROP_ITEM}/${row.cropId}`).then(res=>{
                        alert(res.data);
                        this.getAll();
                    }).catch(err => {
                        console.error(err);
                        alert('删除失败：' + (err.response?.data?.message || err.message || '网络错误'));
                    });
                },
                mohuSearch(){
                    const q = (this.input || '').trim();
                    if (!q) {
                        this.getAll();
                        return;
                    }
                    axios.get(`${API_BASE}${API_PATHS.CROP_LIKE}?cropName=${encodeURIComponent(q)}`).then(res=>{
                        this.listData=res.data;
                        console.log(this.listData)
                    }).catch(err => {
                        console.error(err);
                        alert('查询失败：' + (err.response?.data?.message || err.message || '网络错误'));
                    });
                },
                // 计算畜禽养殖碳排放
                calculateLivestock() {
                    // 验证输入
                    const area = parseFloat(this.livestock.area) || 0;
                    const pig = parseFloat(this.livestock.pig) || 0;
                    const cattle = parseFloat(this.livestock.cattle) || 0;
                    const sheep = parseFloat(this.livestock.sheep) || 0;
                    const donkey = parseFloat(this.livestock.donkey) || 0;
                    const poultry = parseFloat(this.livestock.poultry) || 0;

                    // 计算各类畜禽的碳排放量
                    const pigEmissions = pig * this.livestockCoefficients.pig;
                    const cattleEmissions = cattle * this.livestockCoefficients.cattle;
                    const sheepEmissions = sheep * this.livestockCoefficients.sheep;
                    const donkeyEmissions = donkey * this.livestockCoefficients.donkey;
                    const poultryEmissions = poultry * this.livestockCoefficients.poultry;

                    // 总碳排放量 (tC/年)
                    const totalEmissions = pigEmissions + cattleEmissions + sheepEmissions + 
                                          donkeyEmissions + poultryEmissions;

                    // 碳排放因子 (tC/公顷/年)
                    const emissionFactor = area > 0 ? totalEmissions / area : 0;

                    // 更新结果
                    this.livestockResult.totalEmissions = totalEmissions;
                    this.livestockResult.emissionFactor = emissionFactor;

                    // 显示详细结果
                    let message = '畜禽养殖碳排放计算结果：\n\n';
                    if (pig > 0) message += `猪：${pig}头 → ${pigEmissions.toFixed(3)} tC/年\n`;
                    if (cattle > 0) message += `牛：${cattle}头 → ${cattleEmissions.toFixed(3)} tC/年\n`;
                    if (sheep > 0) message += `羊：${sheep}头 → ${sheepEmissions.toFixed(3)} tC/年\n`;
                    if (donkey > 0) message += `驴：${donkey}头 → ${donkeyEmissions.toFixed(3)} tC/年\n`;
                    if (poultry > 0) message += `家禽：${poultry}只 → ${poultryEmissions.toFixed(3)} tC/年\n`;
                    message += `\n总碳排放量：${totalEmissions.toFixed(3)} tC/年`;
                    if (area > 0) {
                        message += `\n碳排放因子：${emissionFactor.toFixed(3)} tC/公顷/年`;
                    }

                    alert(message);
                },
                // 重置畜禽养殖表单
                resetLivestock() {
                    this.livestock = {
                        area: 0,
                        pig: 0,
                        cattle: 0,
                        sheep: 0,
                        donkey: 0,
                        poultry: 0
                    };
                    this.livestockResult = {
                        totalEmissions: 0,
                        emissionFactor: 0
                    };
                },
                // 预测区域农田CO2排放量
                async predictCO2Emission() {
                    // 验证输入
                    if (!this.regionPrediction.province || !this.regionPrediction.city) {
                        alert('请至少输入省份和城市信息');
                        return;
                    }
                    
                    try {
                        this.co2PredictionResult.loading = true;
                        
                        // 构建请求数据
                        const requestData = {
                            '省': this.regionPrediction.province,
                            '市': this.regionPrediction.city,
                            '县': this.regionPrediction.county || '',
                            '农田农作物总播种面积_千公顷': parseFloat(this.regionPrediction.totalArea) || 0,
                            '小麦播种面积_千公顷': parseFloat(this.regionPrediction.wheatArea) || 0,
                            '玉米播种面积_千公顷': parseFloat(this.regionPrediction.cornArea) || 0,
                            '稻谷播种面积_千公顷': parseFloat(this.regionPrediction.riceArea) || 0,
                            '大豆播种面积_千公顷': parseFloat(this.regionPrediction.soybeanArea) || 0,
                            '小麦产量_万吨': parseFloat(this.regionPrediction.wheatYield) || 0,
                            '玉米产量_万吨': parseFloat(this.regionPrediction.cornYield) || 0,
                            '大豆产量_万吨': parseFloat(this.regionPrediction.soybeanYield) || 0,
                            '稻谷产量_万吨': parseFloat(this.regionPrediction.riceYield) || 0
                        };
                        if (this.regionPrediction.predictionMethod === 'ml') {
                            requestData.method = 'ml';
                        }
                        
                        console.log('发送预测请求:', requestData);
                        
                        // 调用后端接口
                        const response = await axios.post(`${API_BASE}${API_PATHS.PREDICTION_CO2}`, requestData);
                        
                        console.log('预测响应:', response.data);
                        
                        if (response.data.success) {
                            this.co2PredictionResult.emission = response.data.data.co2_emission;
                            this.co2PredictionResult.unit = response.data.data.unit || '';
                            
                            let message = `区域：${response.data.data.province}-${response.data.data.city}`;
                            if (response.data.data.county) {
                                message += `-${response.data.data.county}`;
                            }
                            message += `\n预测CO2排放量：${response.data.data.co2_emission.toFixed(2)} ${response.data.data.unit}`;
                            if (response.data.data.co2_intensity_kg_per_mu != null) {
                                message += `\n强度：${Number(response.data.data.co2_intensity_kg_per_mu).toFixed(4)} kg/亩`;
                            }
                            if (response.data.data.prediction_method) {
                                message += `\n方法：${response.data.data.prediction_method}`;
                            }
                            alert(message);
                        } else {
                            alert('预测失败：' + (response.data.message || '未知错误'));
                        }
                    } catch (error) {
                        console.error('预测请求失败:', error);
                        alert('预测失败：' + (error.response?.data?.message || error.message || '网络错误'));
                    } finally {
                        this.co2PredictionResult.loading = false;
                    }
                },
                // 重置区域预测表单
                resetRegionPrediction() {
                    this.regionPrediction = {
                        predictionMethod: 'empirical',
                        province: '',
                        city: '',
                        county: '',
                        totalArea: 0,
                        wheatArea: 0,
                        cornArea: 0,
                        riceArea: 0,
                        soybeanArea: 0,
                        wheatYield: 0,
                        cornYield: 0,
                        soybeanYield: 0,
                        riceYield: 0
                    };
                    this.co2PredictionResult = {
                        emission: 0,
                        unit: '',
                        loading: false
                    };
                },

            }
};
</script>

<style lang="less" scoped>
.calculate-page {
  padding: 20px;
  background: #f5f7fa;
}

/* ===== 公式卡片 ===== */
.formula-card {
  padding: 20px;
  margin-bottom: 20px;
  border-radius: 12px;
}

.formula-title {
  font-size: 22px;
  font-weight: bold;
  color: #2b7a3b;
  margin-bottom: 10px;
}

.formula-box p {
  text-align: left;
  line-height: 1.9;
  color: #333;
  font-size: 15px;
}

.field-hint {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

/* ===== 表格（绿色扁平风）===== */
.coeff-table-container {
  margin-top: 20px;
}

.coeff-table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 10px;
}

.coeff-table th,
.coeff-table td {
  border: 1px solid #cce7cc;
  padding: 10px;
  text-align: center;
}

.coeff-table th {
  background: #e9f7e9;
  font-weight: bold;
}

/* ===== 搜索栏 + 按钮区域 ===== */
.action-bar {
  display: flex;
  justify-content: space-between;
  margin: 20px 0;
}

.search-box {
  width: 260px;
}

/* 三种绿色按钮 */
.btn-green-1 {
  background: #3da361 !important;
  border-color: #3da361 !important;
  color: white !important;
}

.btn-green-2 {
  background: #4bb56f !important;
  border-color: #4bb56f !important;
  color: white !important;
}

.btn-green-3 {
  background: #63c57f !important;
  border-color: #63c57f !important;
  color: white !important;
}

.btn-area {
  display: flex;
  gap: 12px;
}

/* ===== 列表 ===== */
.table-card {
  padding: 15px;
  border-radius: 12px;
}

.data-table {
  font-size: 14px;
}

/* 修复乱码：强制中文字体 */
.data-table * {
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif !important;
}

/* ===== 分页 ===== */
.pagination {
  margin-top: 15px;
  text-align: center;
}

</style>