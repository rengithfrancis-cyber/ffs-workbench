const {defineConfig}=require('@playwright/test');
module.exports=defineConfig({testDir:'./browser-probes',testMatch:'*.spec.cjs',workers:1,fullyParallel:false,retries:0,
 timeout:60000,expect:{timeout:10000},outputDir:'./browser-finder-final',grep:/finder advertises/,
 reporter:[['list'],['json',{outputFile:'./browser-finder-final/results.json'}]],
 use:{browserName:'chromium',viewport:{width:1440,height:1000},locale:'en-US',timezoneId:'UTC',trace:'retain-on-failure',screenshot:'only-on-failure'}});
