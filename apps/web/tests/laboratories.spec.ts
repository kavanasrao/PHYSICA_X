import { test, expect } from "@playwright/test";
import { calculate } from "../app/laboratory/models";

test("foundation models reproduce analytical reference cases", () => {
  const well = calculate("quantum",2);
  expect(well.result).toBeCloseTo(0.0940075,6);
  expect(well.points.reduce((s,[,y])=>s+y*0.02,0)).toBeCloseTo(1,10);
  const spectrum=calculate("spectra",17);
  expect(spectrum.result).toBe(17);
  expect(spectrum.points.reduce((s,[,y])=>s+y,0)).toBeCloseTo(.5,12);
  expect(calculate("defect",7).result).toBe(93);
  expect(calculate("dimension",83).result).toBeCloseTo(Math.sqrt(5),12);
  expect(calculate("inference",100).result).toBeCloseTo(10000,9);
  expect(calculate("knowledge",1).points[0][1]).toBeCloseTo(28.955024,5);
});

test("each observatory dock control opens its laboratory",async ({page})=>{
  await page.emulateMedia({reducedMotion:"reduce"});
  for(const name of ["Crystal","Quantum","Spectra","Metrology","Defect","Dimension","Inference","Knowledge"]) {
    if (name === "Crystal") await page.goto("/");
    await page.getByRole("navigation",{name:"Laboratories"}).getByRole("link",{name:new RegExp(name)}).click();
    await expect(page).toHaveURL(new RegExp("/laboratory/"+name.toLowerCase()+"$"),{timeout:30000});
    await expect(page.getByRole("heading",{level:1})).toBeVisible();
    await page.getByRole("link",{name:"Observatory",exact:true}).click();
    await expect(page.getByRole("navigation",{name:"Laboratories"})).toBeVisible();
  }
});

