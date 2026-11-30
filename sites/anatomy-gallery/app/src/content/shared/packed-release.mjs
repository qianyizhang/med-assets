import { HASH } from './asset-index.mjs';

export const packKey = sha256 => 'assets/sha256/' + sha256;

export function memberSlice(release, asset) {
  const member = Object.hasOwn(release.members, asset.sha256) && release.members[asset.sha256];
  const pack = member && Object.hasOwn(release.packs, member.pack) && release.packs[member.pack];
  if (!pack || !HASH.test(member.pack) || !Number.isSafeInteger(pack.bytes)
    || !Number.isSafeInteger(member.offset) || member.offset < 0
    || !Number.isSafeInteger(member.bytes) || member.bytes !== asset.bytes || member.bytes < 1
    || member.offset > pack.bytes - member.bytes) return null;
  return { sha256: member.pack, bytes: pack.bytes, offset: member.offset };
}
