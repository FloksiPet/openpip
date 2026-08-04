<?php
declare(strict_types=1);

/**
 * ⚠⚠⚠ УВАГА: ЗАСТАРІЛИЙ ПОРТ (чернетка v1) — НЕ ВИКОРИСТОВУВАТИ В PFORM ЯК Є ⚠⚠⚠
 *
 * Цей файл реалізує ЧЕРНЕТКОВИЙ формат v1 і НЕ відповідає чинній специфікації v3.0
 * (../ARTIKUL_SPEC.md). Перед інтеграцією в PForm порт МУСИТЬ бути оновлений:
 *   - рецепти 1v2/3v2/2v2: колір = optional sRGB uint24 (палітра назва→hex),
 *     волокно = ISO-терміни з аліасами, полотно = торгова назва, flags шириною capacity=16;
 *   - реєстри читати з ../libraries/dictionaries.json (тут — застарілі демо-словники EN);
 *   - НАБІР v2: <артикул головного> "." <суфікс fp32 складу>; склад у sets_catalog.json;
 *   - тест-вектори v3.0 (див. ARTIKUL_SPEC.md; РОЗБІЖНІСТЬ = порт зламано):
 *       футболка/кіт/чорний/бавовна/кулір/M -> 2004600100000000000W0
 *       матрац/кіт/сірий/поліестр/плащівка/300×380/CN -> 200C600R10400GRJR5Y80
 *   - відома вада: canonTail() вимагає ext-intl (Normalizer) — на CLI без intl падає;
 *     додати guard: class_exists('Normalizer') або поліфіл.
 * Джерело істини: ../reference/artikul.py. Чек-лист портування: ../AI_GUIDE.md §10.
 *
 * ─────────────────────────────────────────────────────────────────────────────
 * (Оригінальний заголовок чернетки v1 нижче.)
 *
 * Кодек АРТИКУЛІВ, v1 — порт під PForm (PHP 8.x web).
 * Алгоритм ідентичний референсу artikul_ref.py: ті самі вхідні дані -> ті самі коди.
 *
 * Запуск демо для звірки:  php artikul_codec.php
 *
 * Інтеграція: словники й рецепти тут демо-підмножини. У продакшні:
 *   - Dictionary біндиться до замороженого стандарту (ISO/EN/...) за id+version;
 *   - каталог наборів (Registry::$setMembers) виноситься в MySQL замість in-memory.
 */

// ============================================================================
// 1. Бітпакування (MSB-first) + Crockford Base32
// ============================================================================

final class BitWriter
{
    /** @var int[] */ private array $bits = [];

    public function put(int $value, int $nbits): void
    {
        if ($value < 0 || $value >= (1 << $nbits)) {
            throw new InvalidArgumentException("value $value не влазить у $nbits біт");
        }
        for ($i = $nbits - 1; $i >= 0; $i--) {
            $this->bits[] = ($value >> $i) & 1;
        }
    }

    public function toBytes(): string
    {
        $bits = $this->bits;
        $pad = (8 - (count($bits) % 8)) % 8;
        for ($i = 0; $i < $pad; $i++) $bits[] = 0;
        $out = '';
        for ($i = 0; $i < count($bits); $i += 8) {
            $b = 0;
            for ($j = 0; $j < 8; $j++) $b = ($b << 1) | $bits[$i + $j];
            $out .= chr($b);
        }
        return $out;
    }
}

final class BitReader
{
    /** @var int[] */ private array $bits = [];
    private int $pos = 0;

    public function __construct(string $data)
    {
        $len = strlen($data);
        for ($k = 0; $k < $len; $k++) {
            $byte = ord($data[$k]);
            for ($i = 7; $i >= 0; $i--) $this->bits[] = ($byte >> $i) & 1;
        }
    }

    public function get(int $nbits): int
    {
        if ($this->pos + $nbits > count($this->bits)) {
            throw new RuntimeException("читання за межами потоку");
        }
        $v = 0;
        for ($i = 0; $i < $nbits; $i++) {
            $v = ($v << 1) | $this->bits[$this->pos++];
        }
        return $v;
    }
}

final class Base32
{
    private const ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'; // без I L O U

    public static function encode(string $data): string
    {
        $bits = [];
        $len = strlen($data);
        for ($k = 0; $k < $len; $k++) {
            $byte = ord($data[$k]);
            for ($i = 7; $i >= 0; $i--) $bits[] = ($byte >> $i) & 1;
        }
        $out = '';
        for ($i = 0; $i < count($bits); $i += 5) {
            $v = 0;
            for ($j = 0; $j < 5; $j++) {
                $v = ($v << 1) | ($bits[$i + $j] ?? 0);
            }
            $out .= self::ALPHABET[$v];
        }
        return $out;
    }

    public static function decode(string $text, int $nbytes): string
    {
        $text = strtoupper(str_replace('-', '', trim($text)));
        $rev = self::revTable();
        $bits = [];
        $len = strlen($text);
        for ($k = 0; $k < $len; $k++) {
            $ch = $text[$k];
            if (!isset($rev[$ch])) throw new InvalidArgumentException("недопустимий символ '$ch'");
            $v = $rev[$ch];
            for ($i = 4; $i >= 0; $i--) $bits[] = ($v >> $i) & 1;
        }
        $out = '';
        for ($i = 0; $i < $nbytes * 8; $i += 8) {
            $b = 0;
            for ($j = 0; $j < 8; $j++) $b = ($b << 1) | ($bits[$i + $j] ?? 0);
            $out .= chr($b);
        }
        return $out;
    }

    private static function revTable(): array
    {
        static $rev = null;
        if ($rev !== null) return $rev;
        $rev = [];
        for ($i = 0; $i < strlen(self::ALPHABET); $i++) $rev[self::ALPHABET[$i]] = $i;
        $rev['I'] = 1; $rev['L'] = 1; $rev['O'] = 0; $rev['U'] = $rev['V'];
        return $rev;
    }
}

// ============================================================================
// 2. Заморожені словники (демо). capacity задає бітову ширину, не к-сть записів.
// ============================================================================

final class Dictionary
{
    private array $rev;

    public function __construct(
        public string $id,
        public int $version,
        public int $capacity,
        /** @var string[] */ public array $entries
    ) {
        $this->rev = array_flip($entries);
    }

    public function index(string $name): int
    {
        if (!array_key_exists($name, $this->rev)) {
            throw new InvalidArgumentException("'$name' відсутній у словнику {$this->id}");
        }
        return $this->rev[$name];
    }

    public function name(int $index): string
    {
        return $this->entries[$index] ?? "<{$this->id}#$index>";
    }
}

// ============================================================================
// 3. Кодеки полів
// ============================================================================

const ST_MANDATORY = 'mandatory';
const ST_OPTIONAL  = 'optional';
const ST_DERIVED   = 'derived';

/** Точна бітова ширина для діапазону індексів 0..slots-1 (= ceil(log2(slots))). */
function bitWidth(int $slots): int
{
    return max(1, strlen(decbin(max(1, $slots - 1))));
}

interface Field
{
    public function name(): string;
    public function status(): string;
    public function width(): int;
    public function encode(BitWriter $w, mixed $value): void;
    public function decode(BitReader $r): mixed;
    public function fpSpec(): array; // внесок у відбиток рецепта
}

final class EnumField implements Field
{
    private int $w;
    private int $unset;

    public function __construct(
        private string $name,
        private Dictionary $dict,
        private string $status = ST_MANDATORY
    ) {
        $slots = $dict->capacity + ($status === ST_OPTIONAL ? 1 : 0);
        $this->w = bitWidth($slots);
        $this->unset = $dict->capacity;
    }

    public function name(): string { return $this->name; }
    public function status(): string { return $this->status; }
    public function width(): int { return $this->w; }

    public function encode(BitWriter $w, mixed $value): void
    {
        if ($value === null) {
            if ($this->status !== ST_OPTIONAL) {
                throw new RuntimeException("поле '{$this->name}' обовʼязкове, але порожнє");
            }
            $w->put($this->unset, $this->w);
        } else {
            $w->put($this->dict->index((string)$value), $this->w);
        }
    }

    public function decode(BitReader $r): mixed
    {
        $idx = $r->get($this->w);
        if ($this->status === ST_OPTIONAL && $idx === $this->unset) return null;
        return $this->dict->name($idx);
    }

    public function fpSpec(): array
    {
        return ['enum', $this->dict->id, $this->dict->version,
                $this->dict->capacity, $this->status, $this->w];
    }
}

final class UIntField implements Field
{
    private int $unset;

    public function __construct(
        private string $name,
        private int $bits,
        private string $unit,
        private string $status = ST_MANDATORY
    ) {
        $this->unset = (1 << $bits) - 1;
    }

    public function name(): string { return $this->name; }
    public function status(): string { return $this->status; }
    public function width(): int { return $this->bits; }

    public function encode(BitWriter $w, mixed $value): void
    {
        if ($value === null) {
            if ($this->status !== ST_OPTIONAL) {
                throw new RuntimeException("поле '{$this->name}' обовʼязкове, але порожнє");
            }
            $w->put($this->unset, $this->bits);
            return;
        }
        $w->put((int)$value, $this->bits);
    }

    public function decode(BitReader $r): mixed
    {
        $v = $r->get($this->bits);
        if ($this->status === ST_OPTIONAL && $v === $this->unset) return null;
        return $v;
    }

    public function fpSpec(): array
    {
        return ['uint', $this->bits, $this->unit, $this->status];
    }
}

final class DimField implements Field
{
    public function __construct(
        private string $name,
        private int $n,
        private int $bitsEach,
        private string $unit,
        private string $status = ST_MANDATORY
    ) {}

    public function name(): string { return $this->name; }
    public function status(): string { return $this->status; }
    public function width(): int { return $this->n * $this->bitsEach; }

    public function encode(BitWriter $w, mixed $value): void
    {
        if (!is_array($value) || count($value) !== $this->n) {
            throw new RuntimeException("поле '{$this->name}' очікує {$this->n} компонент");
        }
        foreach ($value as $comp) $w->put((int)$comp, $this->bitsEach);
    }

    public function decode(BitReader $r): mixed
    {
        $out = [];
        for ($i = 0; $i < $this->n; $i++) $out[] = $r->get($this->bitsEach);
        return $out;
    }

    public function fpSpec(): array
    {
        return ['dim', $this->n, $this->bitsEach, $this->unit, $this->status];
    }
}

// ============================================================================
// 4. Хвіст — детермінований відбиток живих міток
// ============================================================================

const TAIL_BYTES = 3;

/** @param array<array{0:string,1:string}> $parts */
function canonTail(array $parts): string
{
    $norm = [];
    foreach ($parts as [$attr, $value]) {
        $v = \Normalizer::normalize($value, \Normalizer::FORM_C);
        $v = trim($v);
        $v = preg_replace('/\s+/u', ' ', $v);
        $norm[] = $attr . "\x1f" . $v;
    }
    return implode("\x1e", $norm);
}

/** @param array<array{0:string,1:string}> $parts */
function tailFingerprint(array $parts): string
{
    return substr(hash('sha256', canonTail($parts), true), 0, TAIL_BYTES);
}

// ============================================================================
// 5. Рецепт + відбиток рецепта (доказ; живе ПРИ рецепті, не в артикулі)
// ============================================================================

final class Recipe
{
    public function __construct(
        public string $typeName,
        public int $recipeId,          // 12 біт
        public int $version,           // 6 біт
        /** @var Field[] */ public array $fields,
        /** @var string[] */ public array $tailAttrs = [],
        public bool $tailRequired = false,
        public bool $isSet = false,
        /** @var array<string,string> */ public array $derivedFormulas = []
    ) {}

    /** @return Field[] */
    public function bodyFields(): array
    {
        return array_values(array_filter(
            $this->fields, fn(Field $f) => $f->status() !== ST_DERIVED
        ));
    }

    public function fingerprint(): string
    {
        $spec = [
            'type'          => $this->typeName,
            'recipe_id'     => $this->recipeId,
            'version'       => $this->version,
            'is_set'        => $this->isSet,
            'fields'        => array_map(fn(Field $f) => [$f->name(), $f->fpSpec()], $this->fields),
            'tail_attrs'    => $this->tailAttrs,
            'tail_required' => $this->tailRequired,
            'derived'       => $this->derivedFormulas,
        ];
        $blob = canonicalJson($spec);
        return hash('sha256', $blob);
    }
}

/** Канонічний JSON: ключі map-ів відсортовані; компактно; unicode не екранується.
 *  (Відповідає Python json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).) */
function canonicalJson(mixed $v): string
{
    if (is_array($v)) {
        $isList = array_keys($v) === range(0, count($v) - 1);
        if ($isList) {
            return '[' . implode(',', array_map('canonicalJson', $v)) . ']';
        }
        ksort($v);
        $parts = [];
        foreach ($v as $k => $val) {
            $parts[] = json_encode((string)$k, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)
                     . ':' . canonicalJson($val);
        }
        return '{' . implode(',', $parts) . '}';
    }
    if (is_bool($v)) return $v ? 'true' : 'false';
    if (is_int($v))  return (string)$v;
    return json_encode($v, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}

final class Registry
{
    /** @var array<string,Recipe> */ private array $byRef = [];
    /** @var array<string,int> */    private array $setCatalog = [];
    /** @var array<int,string[]> */  private array $setMembers = [];
    private int $nextSetNo = 1;

    public function register(Recipe $r): void
    {
        $this->byRef["{$r->recipeId}/{$r->version}"] = $r;
    }

    public function get(int $recipeId, int $version): Recipe
    {
        $key = "$recipeId/$version";
        if (!isset($this->byRef[$key])) {
            throw new RuntimeException("рецепт $recipeId v$version невідомий");
        }
        return $this->byRef[$key];
    }

    /** @param string[] $membersSorted */
    public function setNumberFor(array $membersSorted): int
    {
        $key = implode("\x00", $membersSorted);
        if (!isset($this->setCatalog[$key])) {
            $no = $this->nextSetNo++;
            $this->setCatalog[$key] = $no;
            $this->setMembers[$no] = $membersSorted;
        }
        return $this->setCatalog[$key];
    }

    /** @return string[] */
    public function setMembersOf(int $number): array
    {
        return $this->setMembers[$number] ?? [];
    }
}

// ============================================================================
// 6. Заголовок: ver4 | kind1 | tail1 | recipe_id12 | recipe_ver6  (24 біти)
// ============================================================================

const ENVELOPE_VER = 1;

function writeHeader(BitWriter $w, bool $isSet, bool $hasTail, Recipe $r): void
{
    $w->put(ENVELOPE_VER, 4);
    $w->put($isSet ? 1 : 0, 1);
    $w->put($hasTail ? 1 : 0, 1);
    $w->put($r->recipeId, 12);
    $w->put($r->version, 6);
}

/** @return array{0:int,1:int,2:int,3:int,4:int} ver,kind,tail,rid,rver */
function readHeader(BitReader $r): array
{
    return [$r->get(4), $r->get(1), $r->get(1), $r->get(12), $r->get(6)];
}

// ============================================================================
// 7. ПРОСТА річ
// ============================================================================

/** @return array{0:string,1:string} [code, rawBytes] */
function encodeSimple(Recipe $recipe, array $values, array $tailValues = []): array
{
    if ($recipe->isSet) throw new RuntimeException("encodeSimple викликано для набору");

    $hasTail = false; $tailParts = [];
    if ($recipe->tailAttrs) {
        $present = [];
        foreach ($recipe->tailAttrs as $a) {
            if (!empty($tailValues[$a])) $present[] = [$a, (string)$tailValues[$a]];
        }
        if ($recipe->tailRequired && count($present) !== count($recipe->tailAttrs)) {
            throw new RuntimeException("тип {$recipe->typeName}: хвіст обовʼязковий");
        }
        if ($present) { $hasTail = true; $tailParts = $present; }
    }

    $w = new BitWriter();
    writeHeader($w, false, $hasTail, $recipe);
    foreach ($recipe->bodyFields() as $f) {
        $f->encode($w, $values[$f->name()] ?? null);
    }
    if ($hasTail) {
        $fp = tailFingerprint($tailParts);
        for ($i = 0; $i < strlen($fp); $i++) $w->put(ord($fp[$i]), 8);
    }
    $data = $w->toBytes();
    return [Base32::encode($data), $data];
}

function decodeSimple(Registry $reg, string $code): array
{
    $head = Base32::decode($code, 3);
    [, $kind, $hasTail, $rid, $rver] = readHeader(new BitReader($head));
    $recipe = $reg->get($rid, $rver);

    $bodyBits = 0;
    foreach ($recipe->bodyFields() as $f) $bodyBits += $f->width();
    $totalBits = 24 + $bodyBits + ($hasTail ? TAIL_BYTES * 8 : 0);
    $nbytes = intdiv($totalBits + 7, 8);
    $data = Base32::decode($code, $nbytes);

    $r = new BitReader($data);
    readHeader($r);
    $out = ['_type' => $recipe->typeName, '_recipe' => "{$rid}v{$rver}", '_is_set' => (bool)$kind];
    foreach ($recipe->bodyFields() as $f) $out[$f->name()] = $f->decode($r);
    if ($hasTail) {
        $b = '';
        for ($i = 0; $i < TAIL_BYTES; $i++) $b .= chr($r->get(8));
        $out['_tail_fp'] = bin2hex($b);
    }
    return $out;
}

// ============================================================================
// 8. НАБІР (компактний)
// ============================================================================

/** @param string[] $memberRawBytes
 *  @return array{0:string,1:string,2:int} [code, rawBytes, catalogNo] */
function encodeSet(Registry $reg, Recipe $setRecipe, array $memberRawBytes, ?string $setName = null): array
{
    $membersSorted = $memberRawBytes;
    sort($membersSorted, SORT_STRING);              // порядок надходження не впливає
    $number = $reg->setNumberFor($membersSorted);

    $hasTail = $setName !== null && $setName !== '';
    $w = new BitWriter();
    writeHeader($w, true, $hasTail, $setRecipe);
    $catalogField = $setRecipe->bodyFields()[0];
    $catalogField->encode($w, $number);
    if ($hasTail) {
        $fp = tailFingerprint([['set_name', $setName]]);
        for ($i = 0; $i < strlen($fp); $i++) $w->put(ord($fp[$i]), 8);
    }
    $data = $w->toBytes();
    return [Base32::encode($data), $data, $number];
}

function decodeSet(Registry $reg, string $code): array
{
    $head = Base32::decode($code, 3);
    [, , $hasTail, $rid, $rver] = readHeader(new BitReader($head));
    $setRecipe = $reg->get($rid, $rver);
    $catalogField = $setRecipe->bodyFields()[0];
    $totalBits = 24 + $catalogField->width() + ($hasTail ? TAIL_BYTES * 8 : 0);
    $nbytes = intdiv($totalBits + 7, 8);
    $data = Base32::decode($code, $nbytes);
    $r = new BitReader($data);
    readHeader($r);
    $number = $catalogField->decode($r);
    $members = [];
    foreach ($reg->setMembersOf($number) as $m) {
        $members[] = decodeSimple($reg, Base32::encode($m));
    }
    $out = ['_type' => $setRecipe->typeName, '_is_set' => true,
            'catalog_no' => $number, 'members' => $members];
    if ($hasTail) {
        $b = '';
        for ($i = 0; $i < TAIL_BYTES; $i++) $b .= chr($r->get(8));
        $out['_tail_fp'] = bin2hex($b);
    }
    return $out;
}

// ============================================================================
// 9. ДЕМО-реєстр + приклади (звірка з artikul_ref.py)
// ============================================================================

function buildRegistry(): Registry
{
    $COLOR    = new Dictionary('color/sRGB-pal', 1, 256,
        ['black','white','red','green','blue','yellow','gray','navy']);
    $MATERIAL = new Dictionary('material/ISO2076+1043', 1, 64,
        ['cotton','wool','polyester','leather','abs','pvc','steel','aluminium']);
    $SIZE     = new Dictionary('size/EN13402', 1, 32,
        ['XS','S','M','L','XL','XXL','44','46','48','50','52','54','56']);
    $RADIO    = new Dictionary('radio-model/local', 1, 64, ['RC-X','RC-Y','RC-Z']);

    $reg = new Registry();

    $reg->register(new Recipe('TSHIRT', 1, 1, [
        new EnumField('color', $COLOR, ST_MANDATORY),
        new EnumField('material', $MATERIAL, ST_MANDATORY),
        new EnumField('size', $SIZE, ST_MANDATORY),
        new UIntField('weight_g', 16, 'g', ST_DERIVED),
    ], ['print_name'], false, false, ['weight_g' => 'tshirt-areal-density/1']));

    $reg->register(new Recipe('SET', 2, 1, [
        new UIntField('catalog_no', 20, 'idx', ST_MANDATORY),
    ], ['set_name'], false, true));

    $reg->register(new Recipe('DRONE', 10, 1, [
        new EnumField('color', $COLOR, ST_MANDATORY),
        new UIntField('weight_g', 16, 'g', ST_MANDATORY),
    ], ['model_name'], true));

    $reg->register(new Recipe('RADIO', 11, 1, [
        new EnumField('model', $RADIO, ST_MANDATORY),
        new EnumField('color', $COLOR, ST_MANDATORY),
        new UIntField('weight_g', 16, 'g', ST_MANDATORY),
    ]));

    $reg->register(new Recipe('CASE', 12, 1, [
        new EnumField('material', $MATERIAL, ST_MANDATORY),
        new DimField('dim_mm', 3, 12, 'mm', ST_MANDATORY),
    ]));

    return $reg;
}

function fmt(array $d): string
{
    $parts = [];
    foreach ($d as $k => $v) {
        if (str_starts_with($k, '_')) continue;
        if (is_array($v)) $v = '(' . implode(',', $v) . ')';
        $parts[] = "$k=$v";
    }
    return implode(', ', $parts);
}

// запуск тільки з CLI
if (PHP_SAPI === 'cli' && isset($argv) && realpath($argv[0]) === realpath(__FILE__)) {
    $reg = buildRegistry();

    echo "== Футболка (синя/бавовна/L) ==\n";
    [$c1] = encodeSimple($reg->get(1,1), ['color'=>'blue','material'=>'cotton','size'=>'L']);
    echo "  без хвоста : $c1  (" . strlen($c1) . " симв.)  -> " . fmt(decodeSimple($reg,$c1)) . "\n";

    [$c2] = encodeSimple($reg->get(1,1), ['color'=>'blue','material'=>'cotton','size'=>'L'],
                         ['print_name'=>'гуси на синьому']);
    echo "  + принт    : $c2  (" . strlen($c2) . " симв.)\n";
    echo "  відбиток рецепта TSHIRT v1:\n    " . $reg->get(1,1)->fingerprint() . "\n\n";

    echo "== Набір: дрон p1 sun + пульт + кейс ==\n";
    [$d, $dRaw] = encodeSimple($reg->get(10,1), ['color'=>'gray','weight_g'=>249],
                               ['model_name'=>'p1 sun']);
    [$rc, $rcRaw] = encodeSimple($reg->get(11,1), ['model'=>'RC-X','color'=>'black','weight_g'=>320]);
    [$ca, $caRaw] = encodeSimple($reg->get(12,1), ['material'=>'abs','dim_mm'=>[480,350,150]]);
    echo "  дрон  : $d  (" . strlen($d) . ")\n";
    echo "  пульт : $rc  (" . strlen($rc) . ")\n";
    echo "  кейс  : $ca  (" . strlen($ca) . ")\n";
    [$setCode, , $no] = encodeSet($reg, $reg->get(2,1), [$dRaw, $rcRaw, $caRaw]);
    echo "  НАБІР : $setCode  (" . strlen($setCode) . ")  каталог №$no\n";
    $sd = decodeSet($reg, $setCode);
    foreach ($sd['members'] as $m) {
        echo "    • {$m['_type']}: " . fmt($m) .
             (isset($m['_tail_fp']) ? "  [хвіст {$m['_tail_fp']}]" : "") . "\n";
    }
    echo "\n";

    echo "== Детермінізм ==\n";
    [$a] = encodeSimple($reg->get(1,1), ['color'=>'red','material'=>'wool','size'=>'50']);
    [$b] = encodeSimple($reg->get(1,1), ['size'=>'50','material'=>'wool','color'=>'red']);
    echo "  різний порядок вводу: $a vs $b -> " . ($a === $b ? "ЗБІГ" : "РОЗБІЖНІСТЬ") . "\n";
}
