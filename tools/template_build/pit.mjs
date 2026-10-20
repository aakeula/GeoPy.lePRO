import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const workbook = Workbook.create();
const data = workbook.worksheets.add('Data');
const definitions = workbook.worksheets.add('Definitions');
const examples = workbook.worksheets.add('SYNTHETIC examples');
const headers = ['impact_id', 'sample_index', 'time', 'value'];
data.getRange('A1').write([headers]);
definitions.getRange('A1').write([
  ['Template', 'pit-signal-1', 'Metadata', 'Definition'],
  ['Instructions', 'Enter actual samples on Data. Examples are synthetic and are not imported automatically.', '', ''],
  ['Metadata', 'Save instrument calibration, positions, units and sampling interval per impact in PIT setup.', '', ''],
  ['Scope', 'Experimental pulse echo only. No toe diagnosis, capacity or acceptance.', '', ''],
  ['Field', 'Required', 'Type', 'Definition / units'],
  ['impact_id', 'Required', 'Text', 'Exact ID from saved PIT setup; each impact remains separate.'],
  ['sample_index', 'Required', 'Integer', 'Consecutive original sample index; no gaps, duplicates or reordering.'],
  ['time', 'Required', 'Number', 'Measured time in explicit s/ms/us unit declared for this impact in setup.'],
  ['value', 'Required', 'Number', 'Original measured signal in declared acceleration/velocity unit; explicit scale and offset in setup.'],
  ['Version', 'pit-signal-1', 'No formulas', 'Original file and all sheet/row references are retained.'],
]);
examples.getRange('A1').write([
  headers,
  ['SYN-EXAMPLE-ONLY', 0, 0, 0],
  ['SYN-EXAMPLE-ONLY', 1, 0.1, 0],
]);
for (const sheet of [data, definitions, examples]) {
  sheet.showGridLines = false;
  sheet.getUsedRange().format = {font: {name:'Arial',size:10,color:'#173D4D'},columnWidth:24,rowHeight:28};
  sheet.getRange('A1:D1').format = {fill:'#173D4D',font:{color:'#FFFFFF',bold:true},rowHeight:32};
  sheet.freezePanes.freezeRows(1);
}
definitions.getRange('B1:B10').format.columnWidth = 28;
definitions.getRange('D1:D10').format.columnWidth = 78;
definitions.getRange('A1:D10').format.wrapText = true;
definitions.getRange('A2:D4').format.rowHeight = 62;
definitions.getRange('A6:D10').format.rowHeight = 48;
const preview = new URL('../../output/p11b-template/', import.meta.url);
await fs.mkdir(preview, {recursive:true});
for (const [sheetName,range] of [['Data','A1:D3'],['Definitions','A1:D10'],['SYNTHETIC examples','A1:D3']]) {
  const image = await workbook.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(new URL(sheetName.replaceAll(' ','-')+'.png',preview),new Uint8Array(await image.arrayBuffer()));
}
const output = new URL('../../src/geopy_lepro/resources/import_templates/pit_signal.xlsx',import.meta.url);
await (await SpreadsheetFile.exportXlsx(workbook)).save(output.pathname.replace(/^\/(?:([A-Za-z]):)/,'$1:'));
console.log((await workbook.inspect({kind:'table',range:'Definitions!A1:D10',tableMaxRows:10,tableMaxCols:4,maxChars:1400})).ndjson);
