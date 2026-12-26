<script lang="ts" setup>
import LegalSections from '@/components/LegalSections.vue'
import PageIllustration from '@/components/PageIllustration.vue'

const gdprSections = [
  {
    title: '1. Data Collection and Processing',
    text: 'RetroSpeedLab needs no account. Signing in with Discord is optional and only needed to save highscores and see your personal bests (section 10). Otherwise we only process limited technical metadata needed to keep the services stable and secure. Data processing is purpose-bound and limited to what is necessary.',
  },
  {
    title: '2. Lawful Basis for Processing',
    text: 'Processing is based on applicable GDPR legal grounds, especially providing the RetroSpeedLab website and the highscores you ask us to save, your consent for showing your name and for analytics of your visits, legal obligations, and legitimate interests such as platform security, abuse prevention, and reliability monitoring.',
  },
  {
    title: '3. Data Minimization',
    text: 'The stack is designed for data minimization: we avoid unnecessary trackers and focus on operational telemetry only. Self-hosted analytics and error monitoring are configured to support product quality and security with minimal collection.',
  },
  {
    title: '4. Data Accuracy',
    text: 'We strive to maintain accurate and up-to-date personal data. Individuals have the right to rectify inaccurate or incomplete data concerning them.',
  },
  {
    title: '5. Data Security',
    text: 'We operate core services in a self-hosted setup using Dokku-managed deployments and controlled infrastructure. Depending on the component, services run on Hetzner-hosted systems and dedicated home-server infrastructure, with technical and organizational safeguards against unauthorized access, loss, or alteration.',
  },
  {
    title: '6. Individual Rights',
    text: 'We respect rights under GDPR, including access, rectification, erasure, restriction, objection to processing, and data portability, and provide mechanisms to exercise these rights.',
  },
  {
    title: '7. Lawful Data Transfers',
    text: 'We prioritize European/self-hosted infrastructure to reduce unnecessary cross-border transfer exposure. Where international transfers are required, we apply GDPR-compliant safeguards.',
  },
  {
    title: '8. Data Protection Contact',
    text: 'For inquiries related to data protection or to exercise your rights, contact martin.franke@datenwissenschaften.com.',
  },
  {
    title: '9. Cookies and Tracking Technologies',
    text: 'RetroSpeedLab uses self-hosted Umami for privacy-focused analytics and self-hosted Bugsink for error tracking/diagnostics. On games.retrospeedlab.com, Umami counts how often a game is started and won (the game, the mode and the game version), and the level and frame count where a campaign run ends without a win, by game over or by closing the tab mid-run, and, for a game whose music is under test, which take played and whether the player kept it on for two minutes, muted it or cleared the first level, without cookies and without personal data. The RetroSpeedLab24 pack on itch.io counts the same plays, each cleared level and its page views the same way. On www.retrospeedlab.com, Umami also counts anonymously which sections and game cards were seen and clicked, whether a game was started on games.retrospeedlab.com after the link to it on the home page, and which wording was shown. A random number kept per browser tab in sessionStorage picks that order, wording and music take; it is never sent to analytics or stored. If you sign in and choose to count your visits on Your runs, Umami groups them under a keyed hash (HMAC-SHA256) of your Discord id, never the id itself; you can turn this off there at any time. Each game page on games.retrospeedlab.com asks once per visit for an optional rating of one to five stars for gameplay, graphics, sound, controls and fun; we store the game, its version, a random id of the browser tab and the stars, and your player id only while you are signed in. Deleting your data on Your runs detaches your ratings. We do not rely on ad-tech profiling platforms for this functionality. The embedded Twitch player is provided by Twitch Interactive, Inc. and is subject to its own privacy policy.',
  },
  {
    title: '10. Discord sign-in and highscores',
    text: 'You can sign in with Discord on www.retrospeedlab.com and games.retrospeedlab.com; we ask Discord only for the identify scope. We store your Discord user id, display name and avatar hash, your two choices on Your runs (show your name on the boards, count your visits in analytics), when you first signed in and when we last saw you, and for every highscore you save its time and the inputs the server replays to verify it. We never receive your email and keep no Discord token. We use this to save your highscores, show your personal bests and places on Your runs, and show your Discord name on the boards only after you choose to; until then your runs read Anonymous. Your session is one HttpOnly cookie, retro_speedlab_player, for retrospeedlab.com and its subdomains; it lasts 180 days, is renewed when you use it and is removed when you sign out. A second cookie lives at most 30 minutes and only protects a sign-in in progress. We keep your player until you delete it: Delete my data on Your runs removes it at once and detaches your runs, which stay on the boards as Anonymous and link to no one. You can also ask the data protection contact below.',
    links: [{ label: 'Your runs', href: '/me' }],
  },
  {
    title: '11. YouTube',
    text: 'RetroSpeedLab uses YouTube API Services. Our backend uses the YouTube Data API only to upload our own Shorts to our own channel, and the YouTube Analytics API read-only for aggregate statistics of our own videos: views, watch time, likes and subscribers gained. We store only these aggregate statistics, keep them while our channel is connected to RetroSpeedLab, and never sell or share them. Visitors never sign in with Google, and we never access the data of viewers or other channels. The home page embeds our music video in the privacy-enhanced mode of YouTube (youtube-nocookie.com): when you scroll to the player, YouTube receives your IP address and browser details, and it may store data on your device once you play the video. Access can be revoked at any time in the Google security settings; stored YouTube statistics are deleted within 30 days of revocation or on request via the data protection contact above.',
    links: [
      { label: 'YouTube Terms of Service', href: 'https://www.youtube.com/t/terms' },
      { label: 'Google Privacy Policy', href: 'https://policies.google.com/privacy' },
      { label: 'Google security settings', href: 'https://myaccount.google.com/permissions' },
    ],
  },
  {
    title: '12. Updates to this Statement',
    text: 'This GDPR Compliance Statement may be updated periodically to reflect changes in privacy practices or applicable regulations. Updates will be posted on this website.',
  },
]
</script>

<template>
  <div class="space-y-8">
    <section class="panel space-y-8 p-6 md:p-8">
      <div class="legal-hero">
        <div>
          <p class="eyebrow ornament-rule mb-4">House rules</p>
          <h1 class="display-type text-4xl tracking-wide text-text-primary md:text-5xl">Privacy Statement</h1>
          <p class="mt-3 text-text-secondary leading-relaxed">
            At Dr. Franke Datenwissenschaften OÜ, we are committed to safeguarding the privacy and security of personal
            data in accordance with GDPR and other applicable data protection laws.
          </p>
        </div>
        <PageIllustration
          alt="A brass privacy vault with sealed documents, a key and a glowing lock"
          loading="eager"
          src="/images/pages/page-legal.webp"
        />
      </div>

      <LegalSections :sections="gdprSections" />

      <p class="text-text-secondary leading-relaxed">
        Thank you for entrusting Dr. Franke Datenwissenschaften OÜ with your data. For privacy-related inquiries,
        contact
        <a class="text-primary hover:text-secondary no-underline" href="mailto:martin.franke@datenwissenschaften.com">
          martin.franke@datenwissenschaften.com
        </a>
        .
      </p>

      <p class="text-sm text-text-secondary/70">Last updated: 26/11/26 · © 2026 Dr. Franke Datenwissenschaften OÜ</p>
    </section>
  </div>
</template>
