import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const schemas = JSON.parse(await fs.readFile(new URL('./schema.json', import.meta.url), 'utf8'));
const output = new URL('../../src/geopy_lepro/resources/import_templates/', import.meta.url);
const previews = new URL('../../output/prompt4-templates/', import.meta.url);
for (const [key, schema] of Object.entries(schemas)) {
  const wb = Workbook.create();
  const data = wb.worksheets.add('Data');
  const defs = wb.worksheets.add('Definitions');
  const examples = wb.worksheets.add('Synthetic examples');
  const headers = schema.fields.map(f => f.name);
  data.getRange('A1').write([headers]);
  defs.getRange('A1').write([
    ['GeoPy.lePRO', 'geopy-import-1', schema.title, ''],
    ['Instructions', 'Enter actual records on Data. Examples are synthetic and are never inserted automatically.', '', ''],
    ['Units', 'Confirm source units/datum in wizard. Lengths normalize to metres. No engineering formulas.', '', ''],
    ['Dates/decimals', 'Use ISO YYYY-MM-DD and dot decimals, or explicitly select another interpretation in wizard.', '', ''],
    ['Field', 'Type', 'Requirement', 'Definition / units'],
    ...schema.fields.map(f => [f.name, f.kind, f.required ? 'Required' : 'Optional', f.description]),
  ]);
  const example = schema.example.map((v, i) => {
    const kind = schema.fields[i].kind;
    if (v !== '' && ['number','positive','integer','result'].includes(kind)) return Number(v);
    if (kind === 'date') return new Date(v + 'T00:00:00Z');
    return v;
  });
  examples.getRange('A1').write([headers, example]);
  for (const sheet of [data, defs, examples]) {
    sheet.showGridLines = false;
    const range = sheet.getUsedRange();
    range.format.font = { name: 'Arial', size: 10, color: '#173D4D' };
    range.format.columnWidth = 23;
    range.format.rowHeight = 24;
    sheet.getRangeByIndexes(0, 0, 1, sheet === defs ? 4 : headers.length).format = {
      fill: '#173D4D', font: { color: '#FFFFFF', bold: true }, wrapText: true, rowHeight: 34
    };
    sheet.freezePanes.freezeRows(1);
  }
  defs.getRange('A1:A30').format.columnWidth = 25;
  defs.getRange('B1:B30').format.columnWidth = 28;
  defs.getRange('C1:C30').format.columnWidth = 16;
  defs.getRange('D1:D30').format.columnWidth = 80;
  defs.getRange('A2:D4').format.wrapText = true;
  defs.getRange('A2:D4').format.rowHeight = 44;
  defs.getRange('A5:D5').format = {fill:'#173D4D', font:{color:'#FFFFFF', bold:true}};
  defs.getRange(`D6:D${5+headers.length}`).format.wrapText = true;
  defs.getRange(`D6:D${5+headers.length}`).format.rowHeight = 38;
  for (let i=0;i<schema.fields.length;i++) {
    const kind=schema.fields[i].kind;
    if (kind==='date') examples.getCell(1,i).setNumberFormat('yyyy-mm-dd');
    if (['number','positive','result'].includes(kind)) examples.getCell(1,i).setNumberFormat('0.000');
  }
  wb.recalculate();
  const check=await wb.inspect({kind:'table',range:'Data!A1:E2',tableMaxRows:2,tableMaxCols:5,maxChars:700});
  console.log(key,check.ndjson);
  for (const [sheetName,range] of [['Data','A1:E3'],['Definitions',`A1:D${5+headers.length}`],['Synthetic examples','A1:E3']]) {
    const png=await wb.render({sheetName,range,scale:1,format:'png'});
    await fs.writeFile(new URL(`${key}-${sheetName.replaceAll(' ','-')}.png`,previews),new Uint8Array(await png.arrayBuffer()));
  }
  await (await SpreadsheetFile.exportXlsx(wb)).save(new URL(`${key}.xlsx`,output).pathname.replace(/^\/(?:([A-Za-z]):)/,'$1:'));
}
