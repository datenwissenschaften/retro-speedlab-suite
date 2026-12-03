;(() => {
  const config = document.currentScript.dataset
  const disabledKey = 'umami.disabled'
  const progressEvent = 'speedlab:progress'
  const params = new URLSearchParams(window.location.search)
  const setting = params.get('umami')

  if (!window.location.hostname.endsWith(config.host) || navigator.webdriver) {
    return
  }

  if (setting === 'off') {
    localStorage.setItem(disabledKey, '1')
  } else if (setting === 'on') {
    localStorage.removeItem(disabledKey)
  }

  if (localStorage.getItem(disabledKey) === '1') {
    return
  }

  const script = document.createElement('script')
  script.defer = true
  script.src = `${config.tracker}/script.js`
  script.dataset.websiteId = config.website
  document.head.appendChild(script)

  const game = config.game
  let playing = false
  let won = false
  let level = 0
  let campaign = null

  const track = (mode, outcome, progress) => {
    if (window.umami) window.umami.track(`${mode}-${outcome}`, { game, mode, version: progress.version })
  }

  const endCampaign = () => {
    if (campaign !== null && !campaign.won && window.umami) {
      const { version, level, frames } = campaign.progress
      window.umami.track('campaign-ended', { game, version, level, frames })
    }
    campaign = null
  }

  window.addEventListener(progressEvent, (event) => {
    const progress = event.detail
    const mode = progress.endless ? 'endless' : 'campaign'
    if (progress.playing && !playing) {
      track(mode, 'started', progress)
      campaign = progress.endless ? null : { progress, won: false }
    }
    if (progress.playing && playing && progress.level > level && window.umami) {
      window.umami.track('level-cleared', { game, mode, version: progress.version, level })
    }
    if (progress.won && !won) {
      track('campaign', 'won', progress)
      if (campaign !== null) campaign.won = true
    }
    if (!progress.playing && playing) endCampaign()
    if (progress.playing && campaign !== null) campaign.progress = progress
    playing = progress.playing
    won = progress.won
    level = progress.level
  })

  window.addEventListener('pagehide', endCampaign)
})()
