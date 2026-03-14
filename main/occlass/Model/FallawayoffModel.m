#import "FallawayoffModel.h"

@implementation FallawayoffModel

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary {
    return [[self alloc] initWithDictionary:dictionary];
}

- (instancetype)initWithDictionary:(NSDictionary *)dictionary {
    self = [super init];
    if (self) {
    id value_backoutturn = dictionary[@"backoutturn"];
    if ([value_backoutturn respondsToSelector:@selector(doubleValue)]) { self.backoutturn = [value_backoutturn doubleValue]; }
    id value_mediaputget = dictionary[@"mediaputget"];
    if ([value_mediaputget isKindOfClass:[NSString class]]) { self.mediaputget = value_mediaputget; }
    else if ([value_mediaputget respondsToSelector:@selector(stringValue)]) { self.mediaputget = [value_mediaputget stringValue]; }
    id value_findcarryaway = dictionary[@"findcarryaway"];
    if ([value_findcarryaway isKindOfClass:[NSString class]]) { self.findcarryaway = value_findcarryaway; }
    else if ([value_findcarryaway respondsToSelector:@selector(stringValue)]) { self.findcarryaway = [value_findcarryaway stringValue]; }
    id value_readydownwake = dictionary[@"readydownwake"];
    if ([value_readydownwake respondsToSelector:@selector(doubleValue)]) { self.readydownwake = [value_readydownwake doubleValue]; }
    }
    return self;
}

@end
