import fs from "node:fs/promises";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";
const dir=process.argv[2] || process.cwd();
for (const [src,file] of [['workbook_tables','financial_model'],['dictionary_tables','data_dictionary'],['validation_tables','financial_validation']]) {
 const data=JSON.parse(await fs.readFile(dir+'/'+src+'.json','utf8'));
 const wb=Workbook.create({defaultFont:"Helvetica Neue"}); 
 for(const name of Object.keys(data))wb.worksheets.add(name);
 for(const [name,rows] of Object.entries(data)){
  const s=wb.worksheets.getItem(name),cols=rows[0].length;
  s.showGridLines=false;
  s.getCell(1,1).values=[[name]];
  s.getCell(2,1).values=[[name]];
  const title=s.getRangeByIndexes(1,1,1,cols);
  title.format.font={name:"Helvetica Neue",size:14,bold:true,color:"#233B50"};
  title.format.borders={bottom:{style:"thin",color:"#336B87"}};
  const range=s.getRangeByIndexes(4,1,rows.length,cols);
  range.values=rows;
  range.format.font={name:"Helvetica Neue",size:10,color:"#233B50"};
  range.format.rowHeight=14;
  range.format.verticalAlignment="center";
  const head=s.getRangeByIndexes(4,1,1,cols);
  head.format.fill="#233B50";head.format.font={name:"Helvetica Neue",size:10,bold:true,color:"#FFFFFF"};head.format.wrapText=true;head.format.rowHeight=30;head.format.horizontalAlignment="center";
  for(let c=0;c<cols;c++){
   const strings=rows.slice(0,100).map(r=>String(r[c]??""));
   const width=Math.max(12,Math.min(46,Math.max(...strings.map(x=>x.length))+2));
   const col=s.getRangeByIndexes(4,1+c,rows.length,1);
   col.format.columnWidth=width;
   if(rows.slice(1).some(r=>typeof r[c]==="number")){s.getRangeByIndexes(5,1+c,rows.length-1,1).setNumberFormat("0.000000");}
  }
  s.getRange("A:A").format.columnWidth=2.83203125;
  if(rows.length>15)s.freezePanes.freezeRows(5);
  if(name==='Black-Scholes-Merton'){
    s.getRange('B6:G6').format.fill="#FFF2CC";s.getRange('B6:G6').format.font.color="#0000FF";
    s.getRange('H6:K6').formulas=[[
      '=IF(OR(B6<=0,C6<=0,F6<=0,G6<=0),"n.a.",(LN(B6/C6)+(D6-E6+F6^2/2)*G6)/(F6*SQRT(G6)))',
      '=IF(OR(B6<=0,C6<=0,F6<=0,G6<=0),"n.a.",H6-F6*SQRT(G6))',
      '=IF(OR(B6<=0,C6<=0,F6<0,G6<0),"Invalid",IF(G6=0,MAX(B6-C6,0),IF(F6=0,MAX(B6*EXP(-E6*G6)-C6*EXP(-D6*G6),0),B6*EXP(-E6*G6)*NORMSDIST(H6)-C6*EXP(-D6*G6)*NORMSDIST(I6))))',
      '=IF(OR(B6<=0,C6<=0,F6<0,G6<0),"Invalid",IF(G6=0,MAX(C6-B6,0),IF(F6=0,MAX(C6*EXP(-D6*G6)-B6*EXP(-E6*G6),0),C6*EXP(-D6*G6)*NORMSDIST(-I6)-B6*EXP(-E6*G6)*NORMSDIST(-H6))))'
    ]];
    s.getRange('H6:K6').setNumberFormat('0.000000');s.getRange('H6:K6').format.font.color="#000000";
  }
  if(name==='Research Dashboard'){s.getRange('C12:C13').formulas=[["='Black-Scholes-Merton'!J6"],["='Black-Scholes-Merton'!K6"]];}
 }
 wb.recalculate();
 if(file==='financial_model'){
  const s=wb.worksheets.getItem('Black-Scholes-Merton');console.log('BSM',JSON.stringify(s.getRange('H6:K6').values));
  s.getRange('B6').values=[[110]];wb.recalculate();console.log('spot changed',JSON.stringify(s.getRange('J6:K6').values));
  s.getRange('B6').values=[[100]];wb.recalculate();
 }
 // Export before preview to ensure durable file
 const out=await SpreadsheetFile.exportXlsx(wb);await out.save(dir+'/'+file+'.xlsx');
 console.log('saved',file);
 for(const name of Object.keys(data)){
 try{const image=await wb.render({sheetName:name,range:'A1:'+String.fromCharCode(65+Math.min(data[name][0].length,8))+'9',scale:0.85,format:'png'});await fs.mkdir('/tmp/derivex_wb/render',{recursive:true});await fs.writeFile('/tmp/derivex_wb/render/'+file+'_'+name.replaceAll('/','-')+'.png',new Uint8Array(await image.arrayBuffer()));}catch(e){console.log('render failure',name,e.message);}
 }
}
