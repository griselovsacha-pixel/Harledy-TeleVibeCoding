-- На чистой тестовой схеме после schema.sql. Данные проверки откатываются.
BEGIN;
DO $$
BEGIN
  PERFORM harledy.enroll(11,'aaaaaaaaaaaaaaaa',NULL);
  PERFORM harledy.enroll(22,'bbbbbbbbbbbbbbbb','aaaaaaaaaaaaaaaa');
  PERFORM harledy.enroll(33,'cccccccccccccccc','bbbbbbbbbbbbbbbb');
  PERFORM harledy.enroll(33,'dddddddddddddddd','aaaaaaaaaaaaaaaa');
  PERFORM harledy.enroll(11,'eeeeeeeeeeeeeeee','cccccccccccccccc');
  PERFORM harledy.enroll(44,'ffffffffffffffff','ffffffffffffffff');
  PERFORM harledy.enroll(55,'gggggggggggggggg','zzzzzzzzzzzzzzzz');
  IF EXISTS (SELECT FROM harledy.member WHERE uid IN (11,44,55) AND parent IS NOT NULL)
     OR NOT EXISTS (SELECT FROM harledy.member WHERE uid=33 AND parent=22 AND code='cccccccccccccccc')
     OR EXISTS (SELECT FROM harledy.credit) THEN RAISE EXCEPTION 'attribution'; END IF;
  IF NOT harledy.pass_lesson(33) THEN RAISE EXCEPTION 'first'; END IF;
  IF harledy.pass_lesson(33) THEN RAISE EXCEPTION 'duplicate'; END IF;
  IF harledy.pass_lesson(999) THEN RAISE EXCEPTION 'unknown'; END IF;
  IF NOT EXISTS (SELECT FROM harledy.profile WHERE uid=11 AND points=1 AND indirect=1 AND qualified=0)
     OR NOT EXISTS (SELECT FROM harledy.profile WHERE uid=22 AND points=5 AND qualified=1)
     OR (SELECT count(*) FROM harledy.credit)<>2 THEN RAISE EXCEPTION 'distribution'; END IF;
  PERFORM harledy.pass_lesson(22);
  IF NOT EXISTS (SELECT FROM harledy.profile WHERE uid=11 AND points=6 AND qualified=1 AND joined=1)
     THEN RAISE EXCEPTION 'total'; END IF;
  RAISE NOTICE 'harledy referral checks passed';
END;
$$;
ROLLBACK;
