"use strict";
// 所有前端 API 请求共用的服务器地址
// 由 frontend/.env.development 等环境文件提供
// 不要在前端环境变量中保存任何密钥
Object.defineProperty(exports, "__esModule", { value: true });
exports.API_BASE_URL = void 0;
exports.API_BASE_URL = process.env.TARO_APP_API_BASE_URL;
