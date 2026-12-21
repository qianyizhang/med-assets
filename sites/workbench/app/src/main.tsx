import {createRoot} from 'react-dom/client';
import './workbench.css';
import Qualification from './qualification';
import {loadSession} from './runtime';

const root = createRoot(document.getElementById('root')!);
void loadSession().then(() => root.render(<Qualification/>)).catch(() => {
  root.render(<main className="section-block"><p role="alert">Workbench configuration could not be loaded.</p></main>);
});
