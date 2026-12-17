// Projects' parts drawn in Svelte (HoardUI.projects, issue #444): its list of projects, as rows or tiles with each
// folder's tile among them (ui/ProjectItems.svelte, ui/FolderTile.svelte: issues #246, #250 and #424), the folders'
// sidebar (ui/ProjectFolders.svelte, issue #437), and a project's details beside the list (ui/ProjectDetail.svelte, with
// its picture: ui/ProjectPicture.svelte), a project's own page (ui/ProjectPage.svelte) Add packages (ui/ProjectAddList.svelte) Source control (ui/ProjectGit.svelte), Projects' tabs (ui/ProjectTabs.svelte), and Repositories, Unity and
// folders, Logs and Backups (ui/ProjectRepos.svelte, ui/ProjectSettings.svelte, ui/ProjectLogs.svelte,
// ui/ProjectBackups.svelte). shared.js draws the view around them and makes their models, then puts them
// in their places here; those drawn before (a view drawn again replaces them) are let go first.
import { mount, unmount, flushSync } from 'svelte';
import ProjectItems from './ProjectItems.svelte';
import ProjectFolders from './ProjectFolders.svelte';
import ProjectDetail from './ProjectDetail.svelte';
import ProjectPage from './ProjectPage.svelte';
import ProjectAddList from './ProjectAddList.svelte';
import ProjectGit from './ProjectGit.svelte';
import ProjectTabs from './ProjectTabs.svelte';
import ProjectRepos from './ProjectRepos.svelte';
import ProjectSettings from './ProjectSettings.svelte';
import ProjectLogs from './ProjectLogs.svelte';
import ProjectBackups from './ProjectBackups.svelte';
const SCREENS = { repos: ProjectRepos, settings: ProjectSettings, logs: ProjectLogs, backups: ProjectBackups };
let list = null, side = null, panel = null, page_ = null, adds = null, git_ = null, tabs_ = null, screen_ = null;

// Put a part in place of its placeholder (selector) in box, the one drawn before let go first; null when there's none.
function put(was, box, selector, Part, props, tr) {
  if (was) unmount(was);
  const slot = box.querySelector(selector);
  if (!slot) return null;
  let part = null;
  if (props) flushSync(() => { part = mount(Part, { target: slot.parentNode, anchor: slot, props: { ...props, tr } }); });
  slot.remove();
  return part;
}

// Put the list of projects in place of its placeholder ([data-pj-items]) in box: {projects, folders, tiles}, as
// ProjectItems.svelte says.
export function items(box, props, tr) { list = put(list, box, '[data-pj-items]', ProjectItems, props, tr); }
// Put the folders' sidebar in place of its placeholder ([data-pj-side]) in box: {folders: [{name, index, count}], all,
// loose (how many are in no folder), current (null: all; '': in none; a folder's name), tag}.
export function sidebar(box, props, tr) { side = put(side, box, '[data-pj-side]', ProjectFolders, props, tr); }
// Put a project's details in place of their placeholder ([data-pj-detail]) in box, as ProjectDetail.svelte says.
export function detail(box, props, tr) { panel = put(panel, box, '[data-pj-detail]', ProjectDetail, props, tr); }
// Put a project's own page in place of its placeholder ([data-pj-page]) in box, as ProjectPage.svelte says.
export function page(box, props, tr) { page_ = put(page_, box, '[data-pj-page]', ProjectPage, props, tr); }
// Put Add packages in place of its placeholder ([data-pj-add]) in box, as ProjectAddList.svelte says.
export function add(box, props, tr) { adds = put(adds, box, '[data-pj-add]', ProjectAddList, props, tr); }
// Put a project's Source control tab in place of its placeholder ([data-pj-git]) in box, as ProjectGit.svelte says.
export function git(box, props, tr) { git_ = put(git_, box, '[data-pj-git]', ProjectGit, props, tr); }
// Put Projects' tabs in place of their placeholder ([data-pj-tabs]) in box: {tabs: [{view, label}], current}.
export function tabs(box, props, tr) { tabs_ = put(tabs_, box, '[data-pj-tabs]', ProjectTabs, props, tr); }
// Put one of Projects' own views in place of its placeholder ([data-pj-screen]) in box: [which, model], which being
// repos (ProjectRepos.svelte), settings (ProjectSettings.svelte), logs (ProjectLogs.svelte) or backups
// (ProjectBackups.svelte); null: none.
export function screen(box, which, tr) {
  screen_ = put(screen_, box, '[data-pj-screen]', which ? SCREENS[which[0]] : null, which ? which[1] : null, tr);
}
// What /api/vpm/about read of the project whose details are shown (or that it couldn't be read: error).
export function about(data, error) { if (panel) flushSync(() => panel.about(data, error)); }
// Let go of the list, its sidebar and a project's details (Projects is drawn again, or put away).
export function clear() {
  for (const part of [list, side, panel, page_, adds, git_, tabs_, screen_]) if (part) unmount(part);
  list = side = panel = page_ = adds = git_ = tabs_ = screen_ = null;
}
