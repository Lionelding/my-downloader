import { BrowserRouter, Route, Routes } from 'react-router-dom'
import SearchPage from './pages/SearchPage.jsx'
import ResultPage from './pages/ResultPage.jsx'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/result" element={<ResultPage />} />
      </Routes>
    </BrowserRouter>
  )
}
