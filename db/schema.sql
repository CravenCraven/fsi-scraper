-- One row per course. License and credit live here because every lesson in
-- a course shares them. FSI is public domain; COERLL is CC BY, which means
-- the credit line has to appear wherever its text is shown.
CREATE TABLE IF NOT EXISTS course (
    slug     text PRIMARY KEY,
    title    text NOT NULL,
    provider text NOT NULL,
    url      text NOT NULL,
    license  text NOT NULL,
    credit   text NOT NULL
);

-- One row per downloadable asset found by `discover`.
-- Mirrors fsi_scraper.models.Resource field for field.
CREATE TABLE IF NOT EXISTS resource (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source         text        NOT NULL,
    provider       text        NOT NULL,
    course         text        NOT NULL,
    kind           text        NOT NULL CHECK (kind IN ('pdf', 'audio', 'zip')),
    url            text        NOT NULL UNIQUE,
    filename       text        NOT NULL,
    title          text        NOT NULL,
    section        text,
    ordinal        integer,
    part           text,
    declared_bytes bigint,
    discovered_at  timestamptz NOT NULL DEFAULT now()
);

-- One row per lesson in a course.
CREATE TABLE IF NOT EXISTS lesson (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course    text    NOT NULL REFERENCES course(slug),
    number    integer NOT NULL,
    location  text    NOT NULL,
    title     text    NOT NULL,
    UNIQUE (course, number)
);

-- One row per line of a lesson's dialog, in order.
CREATE TABLE IF NOT EXISTS dialog_line (
    id          bigint  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lesson_id   bigint  NOT NULL REFERENCES lesson(id) ON DELETE CASCADE,
    seq         integer NOT NULL,
    speaker     text,
    text        text    NOT NULL,
    translation text,             -- English, when the source gives one
    page        integer NOT NULL,
    UNIQUE (lesson_id, seq)
);

-- Filled in by `load` for every file that is on disk.
-- ALTER, not CREATE: the table already exists in running databases.
ALTER TABLE resource ADD COLUMN IF NOT EXISTS sha256        text;
ALTER TABLE resource ADD COLUMN IF NOT EXISTS fetched_bytes bigint;

-- P2-03: segments. One row per piece of study material (a dialog line, a
-- word, a grammar form, a question...), whatever course it came from.
-- Decided in P2-02 (Nov 2026) and for Português para principiantes (Dec 2026).

-- A course can have more than one set of lessons that each start at 1
-- (Português para principiantes: lições, preliminary lessons, readings),
-- so a lesson's number only has to be unique inside its part.
-- FSI lessons keep the default part, 'lesson'.
ALTER TABLE lesson ADD COLUMN IF NOT EXISTS part text NOT NULL DEFAULT 'lesson';
ALTER TABLE lesson DROP CONSTRAINT IF EXISTS lesson_course_number_key;
CREATE UNIQUE INDEX IF NOT EXISTS lesson_course_part_number_key
    ON lesson (course, part, number);

-- One row per video. Small for now; clips (kind 'clip') hang off it.
CREATE TABLE IF NOT EXISTS video (
    id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course  text    NOT NULL REFERENCES course(slug),
    number  integer NOT NULL,
    title   text    NOT NULL,
    url     text,
    UNIQUE (course, number)
);

CREATE TABLE IF NOT EXISTS segments (
    id            bigint  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- The folder: a segment sits under a lesson or a video, never both.
    lesson_id     bigint  REFERENCES lesson(id) ON DELETE CASCADE,
    video_id      bigint  REFERENCES video(id)  ON DELETE CASCADE,
    seq           integer NOT NULL,   -- order inside the lesson or video
    kind          text    NOT NULL CHECK (kind IN (
        -- FSI
        'dialog', 'drill', 'frame', 'pronunciation', 'clip',
        -- Português para principiantes (the names its scripts write)
        'word', 'practice_word', 'pair', 'form', 'rule_example',
        'diminutive', 'ending', 'note', 'example', 'syllable', 'consonant',
        'plural', 'paragraph', 'question', 'verse_line', 'footnote',
        'interactive', 'prompt', 'passage', 'explanation')),
    spot          text,               -- the sticky note: "Diálogo 1", "exercise 3.3 C"
    pt            text,               -- Portuguese
    en            text,               -- English
    text          text,               -- mixed English and Portuguese (explanations, notes)
    grammar_point text,
    target_sound  text,
    details       jsonb   NOT NULL DEFAULT '{}',  -- the details box: verb, tense, author...
    CHECK (num_nonnulls(lesson_id, video_id) = 1),
    UNIQUE (lesson_id, seq),
    UNIQUE (video_id, seq)
);

CREATE INDEX IF NOT EXISTS segments_kind_idx ON segments (kind);

-- Audio for a segment. The file lives on the fsi-audio volume; the database
-- keeps where it is and its checksum, not the audio itself.
CREATE TABLE IF NOT EXISTS segment_audio (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    segment_id  bigint NOT NULL REFERENCES segments(id) ON DELETE CASCADE,
    path        text   NOT NULL,      -- relative to the fsi-audio volume
    sha256      text,
    bytes       bigint,
    UNIQUE (segment_id, path)
);
