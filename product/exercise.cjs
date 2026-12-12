module.exports = async ({ click, l, p, view, dl, A, fill, choose, rec, delay }) => {
  await click("animate");
  await p.waitForTimeout(150);
  await click("owner", "1");
  await click("next");
  let x = await dl();
  A.equal(x.state.owners[9], 1);
  A.equal(x.results.jobs.length, 9);
  await fill("#opens", 40);
  await l("#insert button").click();
  await delay();
  A.equal((await dl()).results.jobs.length, 9);
  await fill("#opens", 0);
  await l("#insert button").click();
  await delay();
  A.equal((await dl()).results.jobs.length, 10);
  await click("finish");
  await view("branch");
  await click("_reset");
  await click("finish");
  await click("_tab", "compare");
  let c = (await dl()).results;
  A.deepEqual(
    [c.user.metrics.late, c.user.metrics.metres, c.due.metrics.late, c.due.metrics.metres],
    [11, 48721, 3, 72161],
  );
  await click("speed", 12);
  await choose("city", "yt");
  await view("another city");
  await click("_tab", "field");
  x = (await dl()).results;
  A.deepEqual([x.jobs, x.observed, x.flagged, x.hits], [4320, 46, 285, 10]);
  await choose("alert", "none");
  A.equal((await dl()).results.flagged, 0);
  rec.benchmark = [11, 3, 285, 10];
};
