// Projects' parts drawn in Svelte (HoardUI.projects, issue #444): its tabs (ui/ProjectTabs.svelte), what's above the
// list (ui/ProjectListTop.svelte), its list of projects, as rows or tiles with each folder's tile among them
// (ui/ProjectItems.svelte, ui/FolderTile.svelte: issues #246, #250 and #424), the folders' sidebar
// (ui/ProjectFolders.svelte, issue #437), a project's details beside the list (ui/ProjectDetail.svelte, with its
// picture: ui/ProjectPicture.svelte), those opened with Hoard for Unity and not on the list (ui/ProjectUnlisted.svelte),
// a project's own page (ui/ProjectPage.svelte), Add packages (ui/ProjectAddList.svelte), Source control
// (ui/ProjectGit.svelte), and Repositories, Unity and folders, Logs and Backups (ui/ProjectRepos.svelte,
// ui/ProjectSettings.svelte, ui/ProjectLogs.svelte, ui/ProjectBackups.svelte), New project (ui/ProjectNew.svelte), and what its own lane is doing
// (ui/ProjectJob.svelte). shared.js draws the view around them,
// with a placeholder for each, and makes their models, then puts them in their places here; those drawn before (a
// view drawn again replaces them) are let go first.
import { mount, unmount, flushSync } from 'svelte';
import ProjectTabs from './ProjectTabs.svelte';
import ProjectListTop from './ProjectListTop.svelte';
import ProjectItems from './ProjectItems.svelte';
import ProjectFolders from './ProjectFolders.svelte';
import ProjectDetail from './ProjectDetail.svelte';
import ProjectUnlisted from './ProjectUnlisted.svelte';
import ProjectPage from './ProjectPage.svelte';
import ProjectAddList from './ProjectAddList.svelte';
import ProjectGit from './ProjectGit.svelte';
import ProjectRepos from './ProjectRepos.svelte';
import ProjectSettings from './ProjectSettings.svelte';
import ProjectLogs from './ProjectLogs.svelte';
import ProjectBackups from './ProjectBackups.svelte';
import ProjectNew from './ProjectNew.svelte';
import ProjectJob from './ProjectJob.svelte';
import ProjectFrame from './ProjectFrame.svelte';
import ProjectTiles from './ProjectTiles.svelte';
import ProjectVerPick from './ProjectVerPick.svelte';
import ProjectSuggest from './ProjectSuggest.svelte';
import ProjectLogRows from './ProjectLogRows.svelte';
let job_ = null;
const SCREENS = { repos: ProjectRepos, settings: ProjectSettings, logs: ProjectLogs, backups: ProjectBackups, new: ProjectNew };
// Each part: its placeholder, and the one drawn now (null: none).
const parts = {
  tabs: ['[data-pj-tabs]', null], top: ['[data-pj-top]', null], items: ['[data-pj-items]', null],
  sidebar: ['[data-pj-side]', null], detail: ['[data-pj-detail]', null], unlisted: ['[data-pj-unlisted]', null],
  page: ['[data-pj-page]', null], add: ['[data-pj-add]', null], git: ['[data-pj-git]', null], screen: ['[data-pj-screen]', null],
};

// Put a part in place of its placeholder in box, the one drawn before let go first (none, when props is null).
function put(name, box, Part, props, tr) {
  const part = parts[name];
  if (part[1]) unmount(part[1]);
  part[1] = null;
  const slot = box.querySelector(part[0]);
  if (!slot) return;
  if (props) flushSync(() => { part[1] = mount(Part, { target: slot.parentNode, anchor: slot, props: { ...props, tr } }); });
  slot.remove();
}

// Projects' tabs: {tabs: [{view, label}], current}.
export function tabs(box, props, tr) { put('tabs', box, ProjectTabs, props, tr); }
// What's above the list: {tabs, tiles, low}, as ProjectListTop.svelte says.
export function top(box, props, tr) { put('top', box, ProjectListTop, props, tr); }
// The list of projects: {projects, folders, tiles}, as ProjectItems.svelte says.
export function items(box, props, tr) { put('items', box, ProjectItems, props, tr); }
// The folders' sidebar: {folders: [{name, index, count}], all, loose (how many are in no folder), current (null: all;
// '': in none; a folder's name), tag}.
export function sidebar(box, props, tr) { put('sidebar', box, ProjectFolders, props, tr); }
// A project's details, as ProjectDetail.svelte says.
export function detail(box, props, tr) { put('detail', box, ProjectDetail, props, tr); }
// Those opened with Hoard for Unity and not on the list: {reports, hiddenLeftOut}, as ProjectUnlisted.svelte says.
export function unlisted(box, props, tr) { put('unlisted', box, ProjectUnlisted, props, tr); }
// A project's own page, as ProjectPage.svelte says.
export function page(box, props, tr) { put('page', box, ProjectPage, props, tr); }
// Add packages, as ProjectAddList.svelte says.
export function add(box, props, tr) { put('add', box, ProjectAddList, props, tr); }
// A project's Source control tab, as ProjectGit.svelte says.
export function git(box, props, tr) { put('git', box, ProjectGit, props, tr); }
// One of Projects' own views: [which, model], which being repos, settings, logs, backups or new (null: none).
export function screen(box, which, tr) { put('screen', box, which ? SCREENS[which[0]] : null, which ? which[1] : null, tr); }
// What Projects' own lane is doing now, in box (#pjJob, above every view): {running, message, waiting}, or null
// for nothing; the one shown before is let go first.
export function job(box, props, tr) {
  if (job_) unmount(job_);
  job_ = null;
  box.textContent = '';
  if (props) flushSync(() => { job_ = mount(ProjectJob, { target: box, props: { ...props, tr } }); });
}
// What /api/vpm/about read of the project whose details are shown (or that it couldn't be read: error).
export function about(data, error) { const panel = parts.detail[1]; if (panel) flushSync(() => panel.about(data, error)); }
// The view's own pieces and the bits put in after (by name: frame, part, picks, suggest, logs), and each version
// picker put in a package's row (by the row).
const own = new Map(), picks_ = new Map();
// Draw Part in target from props (in place of what's there, when empty is true), the one drawn before as name let go first.
function draw(name, target, Part, props, empty = true) {
  const was = own.get(name);
  if (was) unmount(was);
  own.delete(name);
  if (!target) return;
  if (empty) target.replaceChildren();
  if (props) flushSync(() => { own.set(name, mount(Part, { target, props })); });
}
// Projects' view in box (#projectsBody): its pieces, as ProjectFrame.svelte says, with a place for each part.
// What was put in the view before (its tab, picks, suggestions, log lines, version pickers) is let go first.
export function frame(box, pieces, tr) {
  for (const name of ['part', 'picks', 'suggest', 'logs']) draw(name, null);
  for (const it of picks_.values()) unmount(it);
  picks_.clear();
  draw('frame', box, ProjectFrame, { pieces, tr });
}
// A project's tab drawn here and not in its page (in box's .pj-part): pieces, as ProjectFrame.svelte says.
export function part(box, pieces, tr) { draw('part', box && box.querySelector('.pj-part'), ProjectFrame, pieces && { pieces, tr }, !!pieces); }
// New project's From your library, before its placeholder in box (ProjectNew's own, left as it is): tiles, as
// ProjectTiles.svelte says.
export function picks(box, m, tr) {
  const slot = box.querySelector('[data-pj-picks]');
  draw('picks', slot && slot.parentNode, ProjectTiles, null, false);
  if (!slot || !m) return;
  flushSync(() => { own.set('picks', mount(ProjectTiles, { target: slot.parentNode, anchor: slot, props: { m, tr } })); });
}
// New project's packages that what's put in needs, in box (#pjSuggest): {found: [{package, repo, added}]}.
export function suggest(box, m, tr) { draw('suggest', box, ProjectSuggest, m && { m, tr }); }
// Logs' lines, in box (#pjLogRows): {rows: [{level, time, levelName, message}]}.
export function logRows(box, m) { draw('logs', box, ProjectLogRows, { m }); }
// A ticked package's version picker at the end of its row li ({name, label, versions, picked}; null: none), the one
// there before let go first.
export function verPick(li, m, tr) {
  const was = picks_.get(li);
  if (was) unmount(was);
  picks_.delete(li);
  if (m) flushSync(() => { picks_.set(li, mount(ProjectVerPick, { target: li, props: { m, tr } })); });
}
// Let go of every part (Projects is drawn again, or put away).
export function clear() {
  for (const it of own.values()) unmount(it);
  own.clear();
  for (const it of picks_.values()) unmount(it);
  picks_.clear();
  for (const part of Object.values(parts)) { if (part[1]) unmount(part[1]); part[1] = null; }
}
