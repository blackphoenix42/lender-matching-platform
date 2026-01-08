import axios from "axios";

// For GitHub Pages, use the backend API URL from environment or default
// You can set this in GitHub repository settings > Secrets > Actions
const API_BASE = import.meta.env.VITE_API_BASE || 
  (import.meta.env.PROD 
    ? "https://your-backend-api.herokuapp.com" // Replace with your deployed backend URL
    : "http://localhost:8000");

export const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" }
});
