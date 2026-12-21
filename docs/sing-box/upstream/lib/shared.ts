export const appName = "sing-box";
export const docsRoute = "/docs";
export const site = "https://sing-box.sagernet.org";
export const gitConfig = {
  user: "SagerNet",
  repo: "sing-box",
  branch: "testing",
};

const revision = process.env.GITHUB_SHA?.slice(0, 12);

export function assetUrl(path: string) {
  return revision ? `${path}?v=${revision}` : path;
}
