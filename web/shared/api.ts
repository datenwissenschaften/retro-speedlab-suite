import axios from 'axios'

export const API_BASE_URL = 'https://api.retrospeedlab.com'

export const api = axios.create({ baseURL: API_BASE_URL })
