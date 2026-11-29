import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',workers:1,timeout:90000,use:{baseURL:'http://127.0.0.1:8765',browserName:'chromium',launchOptions:{executablePath:process.env.STEPPE_BROWSER||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}},reporter:[['list'],['json',{outputFile:'../evidence/milestone2/browser-tests.json'}]]});
