<script lang="ts" setup>
import PageIllustration from '@/components/PageIllustration.vue'
import { CONTACT_EMAIL } from '@/channels'

const companyDetails = ['Dr. Franke Datenwissenschaften OÜ', 'Sepapaja tn 6', '15551 Tallinn', 'Estonia']

const registryDetails = ['Commercial Register Number: 16803592', 'VAT Identification Number: EE102649275']

const contactDetails = [
  'Managing Director: Dr. Martin Franke',
  `Email: ${CONTACT_EMAIL}`,
  'Responsible for Content: Dr. Franke Datenwissenschaften OÜ',
]

const legalNotes = [
  'Dr. Franke Datenwissenschaften OÜ is a registered company in Estonia, and this imprint serves as the legally required disclosure of information following European regulations.',
  'The content, design, and images on this website are the intellectual property of Dr. Franke Datenwissenschaften OÜ and are protected by copyright laws. Any unauthorized use, reproduction, or distribution of the materials on this site is strictly prohibited.',
  'All trademarks, service marks, and trade names used on this website are the property of Dr. Franke Datenwissenschaften OÜ unless otherwise specified. Use of these marks without written permission may constitute a violation of intellectual property laws.',
  'Permission is granted to electronically copy and print hard copies of pages from this website solely for personal, non-commercial purposes. Any other use requires prior written permission.',
]
</script>

<template>
  <div class="space-y-8">
    <section class="panel space-y-8 p-6 md:p-8">
      <div class="legal-hero">
        <div>
          <p class="eyebrow ornament-rule mb-4">House rules</p>
          <h1 class="display-type text-4xl tracking-wide text-text-primary md:text-5xl">Imprint</h1>
          <p class="mt-3 text-text-secondary leading-relaxed">
            Legally required company information for Dr. Franke Datenwissenschaften OÜ.
          </p>
        </div>
        <PageIllustration
          alt="A brass document vault containing sealed legal papers"
          loading="eager"
          src="/images/pages/page-legal.webp"
        />
      </div>

      <div>
        <h2 class="display-type text-lg tracking-wide text-text-primary">Company Address</h2>
        <ul class="mt-3 space-y-1 text-text-secondary">
          <li v-for="line in companyDetails" :key="line">{{ line }}</li>
        </ul>
      </div>

      <div>
        <h2 class="display-type text-lg tracking-wide text-text-primary">Registration</h2>
        <ul class="mt-3 space-y-1 text-text-secondary">
          <li v-for="line in registryDetails" :key="line">{{ line }}</li>
        </ul>
      </div>

      <div>
        <h2 class="display-type text-lg tracking-wide text-text-primary">Contact & Responsibility</h2>
        <ul class="mt-3 space-y-1 text-text-secondary">
          <li v-for="line in contactDetails" :key="line">{{ line }}</li>
        </ul>
      </div>

      <div>
        <h2 class="display-type text-lg tracking-wide text-text-primary">Legal Notice</h2>
        <ul class="mt-3 space-y-3 text-text-secondary leading-relaxed">
          <li v-for="note in legalNotes" :key="note">{{ note }}</li>
        </ul>
        <p class="mt-4 text-text-secondary">
          If you have any questions or concerns, please contact
          <a class="text-primary hover:text-secondary no-underline" href="mailto:martin.franke@datenwissenschaften.com">
            martin.franke@datenwissenschaften.com
          </a>
          .
        </p>
      </div>
    </section>
  </div>
</template>
