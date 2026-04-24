/**
 * 碳效知识目录树的权威源为：
 * backend/src/main/resources/portal/carbon-knowledge-tree.json
 * 由 PortalSeedRunner 在库为空时灌入 carbon_knowledge_node。
 * 若需更新词条，请直接编辑上述 JSON 或走管理端/数据库，勿再依赖前端静态文件。
 */
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const canonical = path.join(__dirname, '../src/main/resources/portal/carbon-knowledge-tree.json');
console.log('碳效知识树源文件:', canonical);
