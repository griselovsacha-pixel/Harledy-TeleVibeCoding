-- Один бот на схему. Одноразовая миграция в отдельной БД или свободной схеме.
BEGIN;
CREATE SCHEMA harledy;
REVOKE ALL ON SCHEMA harledy FROM PUBLIC;
CREATE TABLE harledy.member (
    uid bigint PRIMARY KEY CHECK (uid > 0),
    code text NOT NULL UNIQUE CHECK (code ~ '^[A-Za-z0-9_-]{16}$'),
    parent bigint REFERENCES harledy.member(uid),
    joined_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    passed_at timestamptz,
    CHECK (parent IS DISTINCT FROM uid)
);
CREATE INDEX member_parent ON harledy.member(parent);
CREATE TABLE harledy.credit (
    guest bigint NOT NULL REFERENCES harledy.member(uid),
    tier smallint NOT NULL CHECK (tier IN (1,2)),
    recipient bigint NOT NULL REFERENCES harledy.member(uid),
    points integer NOT NULL CHECK (points > 0),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(guest,tier),
    UNIQUE (guest,recipient),
    CHECK (guest <> recipient)
);
CREATE INDEX credit_recipient ON harledy.credit(recipient);

CREATE FUNCTION harledy.enroll(who bigint, own_code text, invitation text)
RETURNS text LANGUAGE plpgsql AS $$
DECLARE result text;
BEGIN
    INSERT INTO harledy.member(uid,code,parent)
    VALUES (who,own_code,(SELECT uid FROM harledy.member
                          WHERE code=invitation AND uid<>who))
    ON CONFLICT (uid) DO NOTHING;
    SELECT code INTO STRICT result FROM harledy.member WHERE uid=who;
    RETURN result;
END;
$$;

-- Вызывать только после проверки условия на сервере. Один вызов = одна транзакция.
CREATE FUNCTION harledy.pass_lesson(who bigint)
RETURNS boolean LANGUAGE plpgsql AS $$
DECLARE direct_id bigint;
        indirect_id bigint;
BEGIN
    UPDATE harledy.member SET passed_at=clock_timestamp()
        WHERE uid=who AND passed_at IS NULL RETURNING parent INTO direct_id;
    IF NOT FOUND THEN RETURN false; END IF;
    IF direct_id IS NOT NULL THEN
        INSERT INTO harledy.credit(guest,tier,recipient,points)
            VALUES (who,1,direct_id,5);
        SELECT parent INTO indirect_id FROM harledy.member WHERE uid=direct_id;
        IF indirect_id IS NOT NULL THEN
            INSERT INTO harledy.credit(guest,tier,recipient,points)
                VALUES (who,2,indirect_id,1);
        END IF;
    END IF;
    RETURN true;
END;
$$;
CREATE VIEW harledy.profile AS
SELECT m.uid, m.code, (m.passed_at IS NOT NULL) AS passed,
       (SELECT count(*) FROM harledy.member WHERE parent=m.uid) AS joined,
       (SELECT count(*) FROM harledy.credit WHERE recipient=m.uid AND tier=1) AS qualified,
       (SELECT count(*) FROM harledy.credit WHERE recipient=m.uid AND tier=2) AS indirect,
       (SELECT coalesce(sum(points),0) FROM harledy.credit WHERE recipient=m.uid) AS points
FROM harledy.member m;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA harledy FROM PUBLIC;
COMMIT;
