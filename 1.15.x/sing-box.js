const { type, name } = $arguments
const compatible_outbound = {
  tag: 'COMPATIBLE',
  type: 'direct',
}

const INFO_NODE_REGEX = /剩余|到期|流量|官网|重置|过期|套餐|订阅|网址|客服|通知|群组|频道|公告|维护|失联|最新域名|Traffic|Expire|Reset/i
const REGION_RULES = [
  {
    tags: ['🇭🇰 香港手动', '🇭🇰 香港自动'],
    regex: /港|🇭🇰|(?:^|[^a-z])(?:hk|hong\s*kong)(?:[^a-z]|$)/i,
  },
  {
    tags: ['🇨🇳 台湾手动', '🇨🇳 台湾自动'],
    regex: /台|臺|新北|高雄|彰化|🇹🇼|(?:^|[^a-z])(?:tw|taiwan|taipei)(?:[^a-z]|$)/i,
  },
  {
    tags: ['🇯🇵 日本手动', '🇯🇵 日本自动'],
    regex: /日本|东京|大阪|埼玉|🇯🇵|(?:^|[^a-z])(?:jp|japan|tokyo|osaka)(?:[^a-z]|$)/i,
  },
  {
    tags: ['🇸🇬 狮城手动', '🇸🇬 狮城自动'],
    regex: /新加坡|狮城|獅城|坡|🇸🇬|(?:^|[^a-z])(?:sg|singapore)(?:[^a-z]|$)/i,
  },
  {
    tags: ['🇺🇲 美国手动', '🇺🇲 美国自动'],
    regex: /(?:^|[^南拉北])美(?!洲)|洛杉矶|硅谷|西雅图|圣何塞|达拉斯|芝加哥|纽约|🇺🇸|🇺🇲|(?:^|[^a-z])(?:us|usa|united\s*states)(?:[^a-z]|$)/i,
  },
]
const REGION_TAGS = new Set(REGION_RULES.flatMap(rule => rule.tags))

let compatible
let config = JSON.parse($files[0])
let proxies = await produceArtifact({
  name,
  type: /^1$|col/i.test(type) ? 'collection' : 'subscription',
  platform: 'sing-box',
  produceType: 'internal',
})

const filteredProxies = proxies.filter(p => !INFO_NODE_REGEX.test(p.tag))
if (filteredProxies.length > 0) {
  proxies = filteredProxies
}

config.outbounds.push(...proxies)

config.outbounds.forEach(i => {
  if (['🐸 手动选择', '♻️ 自动选择'].includes(i.tag)) {
    i.outbounds.push(...getTags(proxies))
  }
  for (const rule of REGION_RULES) {
    if (rule.tags.includes(i.tag)) {
      i.outbounds.push(...getTags(proxies, rule.regex))
    }
  }
})

const emptyRegionTags = new Set(
  config.outbounds
    .filter(o => REGION_TAGS.has(o.tag) && Array.isArray(o.outbounds) && o.outbounds.length === 0)
    .map(o => o.tag)
)

if (emptyRegionTags.size > 0) {
  config.outbounds = config.outbounds.filter(o => !emptyRegionTags.has(o.tag))
  config.outbounds.forEach(o => {
    if (Array.isArray(o.outbounds)) {
      o.outbounds = o.outbounds.filter(tag => !emptyRegionTags.has(tag))
      if (o.default && emptyRegionTags.has(o.default)) {
        delete o.default
      }
    }
  })
}

config.outbounds.forEach(outbound => {
  if (Array.isArray(outbound.outbounds) && outbound.outbounds.length === 0) {
    if (!compatible) {
      config.outbounds.push(compatible_outbound)
      compatible = true
    }
    outbound.outbounds.push(compatible_outbound.tag)
  }
})

$content = JSON.stringify(config, null, 2)

function getTags(proxies, regex) {
  return (regex ? proxies.filter(p => regex.test(p.tag)) : proxies).map(p => p.tag)
}
