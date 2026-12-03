import { defineCustomElement } from 'vue'
import OracleElement from './OracleElement.vue'

// <rsl-oracle> floats the Oracle's jar at the bottom right; <rsl-oracle page> shows the cabinet as the whole page.
customElements.define('rsl-oracle', defineCustomElement(OracleElement))
