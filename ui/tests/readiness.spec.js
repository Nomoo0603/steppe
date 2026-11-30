import {test,expect} from '@playwright/test';
test('NVIDIA evidence, limits and actual receipt are displayed',async({page})=>{
 await page.setViewportSize({width:1440,height:1100});await page.goto('/');await page.getByRole('tab',{name:'Planning experiments'}).click();
 await expect(page.getByRole('heading',{name:'International reference validation'})).toBeVisible();
 await expect(page.getByRole('cell',{name:'Not executed',exact:true})).toHaveCount(1);
 await expect(page.getByText('NVIDIA VERIFIED · BILLING PENDING')).toBeVisible();
 await expect(page.getByRole('cell',{name:'Measured · 4 runs',exact:true})).toHaveCount(2);
 const receipt=await page.request.get('/api/nvidia-receipt');expect(receipt.ok()).toBeTruthy();const payload=(await receipt.json()).payload;expect(payload.technical_acceptance).toBe(true);expect(payload.measurements.accepted_benchmark_outputs).toBe(800);expect(payload.cost.actual_attributable_usd).toBeNull();
 await expect(page.locator('tr.recommended')).toHaveText(/steppe/);
 for(const url of ['/api/reference-report','/api/pilot-proposal']){let r=await page.request.get(url);expect(r.ok()).toBeTruthy();expect((await r.body()).subarray(0,5).toString()).toBe('%PDF-');}
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:'../evidence/milestone3/desktop-nvidia-results.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
 await page.screenshot({path:'../evidence/milestone3/mobile-nvidia-results.png',fullPage:true});
});
