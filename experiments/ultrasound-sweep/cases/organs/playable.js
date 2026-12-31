import {abdominalChapters} from './playable-abdomen.js';
import {thyroidChapters, breastChapters} from './playable-neck-breast.js';

const acquisition = {abdomen: abdominalChapters, thyroid: thyroidChapters, breast: breastChapters};

export function chapters(record) {
  return acquisition[record.family](record);
}
