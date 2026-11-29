import {test,expect} from '@playwright/test';
test('reference evidence remains pending and report links work',async({page})=>{
 await page.setViewportSize({width:1440,height:1100});await page.goto('/');await page.getByRole('tab',{name:'Planning experiments'}).click();
 await expect(page.getByRole('heading',{name:'International reference validation'})).toBeVisible();
 await expect(page.getByRole('cell',{name:'Not executed',exact:true})).toHaveCount(3);
 await expect(page.locator('tr.recommended')).toHaveText(/steppe/);
 for(const url of ['/api/reference-report','/api/pilot-proposal']){let r=await page.request.get(url);expect(r.ok()).toBeTruthy();expect((await r.body()).subarray(0,5).toString()).toBe('%PDF-');}
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:'../evidence/milestone3/desktop-experiments.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
 await page.screenshot({path:'../evidence/milestone3/mobile-comparison.png',fullPage:true});
});
