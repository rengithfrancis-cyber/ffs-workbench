const c=require('./playwright.config.cjs');module.exports={...c,testMatch:'**/codex-*.spec.cjs',outputDir:'probe-results',reporter:[['list'],['json',{outputFile:'probe-results/results.json'}]]};
